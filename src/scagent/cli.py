"""Command line: run scagent's MCP server, and inspect analyses, skills, and environments."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Any

from dotenv import dotenv_values, load_dotenv

from scagent import home, resources
from scagent.capabilities.readiness import (
    probe_environments,
    probe_packages,
)
from scagent.capabilities.registry import CapabilityRegistry
from scagent.errors import EnvironmentProfileError, ScagentError
from scagent.execution import EnvironmentBroker, EnvironmentRegistry, host
from scagent.home import HostConfig
from scagent.session import AnalysisSession
from scagent.state.retention import propose_prune, read_state_without_opening
from scagent.state.store import SessionStore
from scagent.state.trace import render_lineage


def _load_environment_files() -> None:
    """Secrets such as TAVILY_API_KEY: $SCAGENT_ENV_FILE, else ~/.scagent/.env, else a checkout's.

    Variables already set in the environment win, except empty or unfilled ones: an MCP client
    passes ``""`` or a literal ``${user_config.tavily_api_key}`` for an option the user left blank,
    and that must not hide the value in the file.
    """

    configured = os.environ.get("SCAGENT_ENV_FILE")
    checkout = resources.checkout_root()
    candidates = [Path(configured).expanduser()] if configured else [home.env_file()]
    if not configured and checkout is not None:
        candidates.append(checkout / ".env")
    for candidate in candidates:
        if not candidate.is_file():
            continue
        for key in dotenv_values(candidate):
            value = os.environ.get(key)
            if value is not None and (not value.strip() or value.startswith("${")):
                del os.environ[key]
        load_dotenv(candidate, override=False)


def _default_skills_root() -> Path:
    configured = os.environ.get("SCAGENT_SKILLS_DIR")
    return Path(configured).expanduser() if configured else resources.skills_root()


def _analysis_folder(args: argparse.Namespace, analysis_id: str) -> Path:
    """An analysis folder: under --sessions-root when given, else wherever the index says."""

    from scagent.server.analyses import indexed_folders

    root = getattr(args, "sessions_root", None)
    if root:
        return Path(root).expanduser().resolve() / analysis_id
    folder = indexed_folders().get(analysis_id)
    if folder is None:
        raise ScagentError(f"no known analysis {analysis_id!r}; pass --sessions-root")
    return folder


def _skills_root(args: argparse.Namespace) -> Path:
    value = getattr(args, "skills_root", None)
    return Path(value).expanduser() if value else _default_skills_root()


def _environment_broker(args: argparse.Namespace) -> EnvironmentBroker | None:
    """This machine's compute, or None before ``scagent setup`` has been run.

    ``--environments-file`` (or $SCAGENT_ENVIRONMENTS_FILE) names a complete hand-written profile
    instead, for machines set up some other way.
    """

    explicit = getattr(args, "environments_file", None) or os.environ.get(
        "SCAGENT_ENVIRONMENTS_FILE"
    )
    if explicit:
        return EnvironmentBroker(EnvironmentRegistry.from_path(Path(explicit).expanduser()))
    config = HostConfig.load()
    return EnvironmentBroker(host.registry(config)) if config is not None else None


def _print_json(value: Any) -> None:
    print(json.dumps(value, indent=2, sort_keys=True))


def _cmd_session_new(args: argparse.Namespace) -> int:
    session = AnalysisSession.create(Path(args.sessions_root).expanduser(), title=args.title)
    _print_json(session.summary())
    return 0


def _cmd_session_list(args: argparse.Namespace) -> int:
    from scagent.server.analyses import AnalysisCatalog

    if args.sessions_root:
        _print_json([item.to_dict() for item in SessionStore.list_sessions(args.sessions_root)])
    else:
        _print_json(AnalysisCatalog().list())
    return 0


def _cmd_session_show(args: argparse.Namespace) -> int:
    folder = _analysis_folder(args, args.session_id)
    session = AnalysisSession.resume(folder.parent, folder.name)
    value = session.summary()
    value["events"] = [event.to_dict() for event in session.store.events()]
    _print_json(value)
    return 0


def _cmd_session_lineage(args: argparse.Namespace) -> int:
    session: Path | None = None
    if args.session:
        folder = Path(args.session).expanduser()
        is_folder = (folder / "state.json").is_file()
        session = folder if is_folder else _analysis_folder(args, args.session)
    elif not args.targets:
        raise ScagentError("name an output to trace, or pass --session to trace the active version")
    print(render_lineage(args.targets, session), end="")
    return 0


def _cmd_session_storage(args: argparse.Namespace) -> int:
    """Report artifact storage and what an unreachable-version prune would actually reclaim.

    Observes without mutating: the checkpoint is read directly rather than through
    ``AnalysisSession.resume``, which would take the session lock, replay events, rewrite
    ``state.json``, possibly migrate and append an event, and refresh the derived output view.

    Totals are segregated by whether a session's topology can be trusted. Summing every candidate
    would put an unverified figure in the most prominent position, which is how a report that warns
    correctly still misleads.
    """

    from scagent.server.analyses import indexed_folders

    if args.session_id:
        folders = [_analysis_folder(args, args.session_id)]
    elif args.sessions_root:
        root = Path(args.sessions_root).expanduser().resolve()
        folders = [root / item.session_id for item in SessionStore.list_sessions(root)]
    else:
        folders = list(indexed_folders().values())
    reports = []
    for folder in folders:
        state = read_state_without_opening(folder)
        reports.append(
            propose_prune(
                folder,
                session_id=folder.name,
                lineage=state.get("lineage") or {},
                artifacts=state.get("artifacts") or {},
            ).to_dict()
        )
    if args.session_id:
        _print_json(reports[0])
        return 0

    def _sum(rows: list[dict[str, Any]], block: str, *keys: str) -> dict[str, int]:
        return {key: sum(row[block][key] for row in rows) for key in keys}

    trusted = [row for row in reports if row["notes"].get("topology_reliable")]
    untrusted = [row for row in reports if not row["notes"].get("topology_reliable")]
    _print_json(
        {
            "sessions": reports,
            "totals": _sum(
                reports, "session_total", "apparent_bytes", "unique_bytes", "files"
            ),
            # The only figure a prune may act on.
            "verified_reclaimable": _sum(
                trusted, "candidate_total", "apparent_bytes", "shared_bytes", "reclaimable_bytes"
            )
            | {"sessions": len(trusted)},
            # Reported separately and never added to the above: these sessions' topology cannot
            # identify abandoned work, so their candidates are not evidence of anything.
            "unverified_excluded": _sum(
                untrusted, "candidate_total", "apparent_bytes", "reclaimable_bytes"
            )
            | {
                "sessions": len(untrusted),
                "session_ids": [row["session_id"] for row in untrusted],
            },
        }
    )
    return 0


def _cmd_session_fork(args: argparse.Namespace) -> int:
    folder = _analysis_folder(args, args.session_id)
    session = AnalysisSession.resume(folder.parent, folder.name)
    forked = session.fork(title=args.title, session_id=args.new_session_id)
    _print_json(forked.summary())
    return 0


def _cmd_capability_list(args: argparse.Namespace) -> int:
    packages = CapabilityRegistry(_skills_root(args)).discover()
    _print_json(
        [
            package.manifest.to_dict()
            | {
                "root": str(package.root),
                "instructions_path": str(package.instructions_path),
                "fingerprint": package.fingerprint,
            }
            for package in packages
        ]
    )
    return 0


def _cmd_capability_validate(args: argparse.Namespace) -> int:
    registry = CapabilityRegistry(_skills_root(args))
    packages = registry.discover()
    skills = registry.skills()
    readiness = probe_packages(packages, broker=_environment_broker(args))
    _print_json(
        {
            "status": "pass",
            "skills_root": str(_skills_root(args).expanduser().resolve()),
            "skills": len(skills),
            "executable_skills": len(packages),
            "tools": sum(len(package.manifest.tools) for package in packages),
            "readiness": [report.to_dict() for report in readiness],
        }
    )
    return 0


def _cmd_setup(args: argparse.Namespace) -> int:
    from scagent.setup import SetupOptions, run

    return run(
        SetupOptions(
            envs_dir=Path(args.envs_dir).expanduser() if args.envs_dir else None,
            cpu_only=args.cpu,
            site=args.site,
            pixi=args.pixi,
            dry_run=args.dry_run,
            prune=args.prune,
        )
    )


def _cmd_doctor_environment(args: argparse.Namespace) -> int:
    broker = _environment_broker(args)
    if broker is None:
        raise ScagentError(
            f"compute environments are not set up on this machine ({home.config_path()} is "
            "missing); run scagent setup"
        )
    results = broker.probe_all()
    _print_json(results)
    return 0 if all(item.get("available", True) for item in results) else 1


def _add_sessions_root(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--sessions-root",
        help="a folder holding analyses (default: every analysis scagent knows about)",
    )


def _add_skills_root(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--skills-root",
        help="skill-package directory (default: $SCAGENT_SKILLS_DIR or ./skills)",
    )


def _add_environments_file(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--environments-file",
        help="a hand-written compute profile to use instead of what scagent setup recorded",
    )

def _build_server(args: argparse.Namespace) -> Any:
    import logging

    from scagent.server import AnalysisCatalog, build_server

    logging.basicConfig(stream=sys.stderr, level=logging.WARNING, format="scagent: %(message)s")
    logging.getLogger("scagent").setLevel(logging.INFO)

    try:
        broker = _environment_broker(args)
    except EnvironmentProfileError as exc:
        # Serve anyway: in-process tools still work, and compute tools say what is missing.
        print(f"scagent: compute environments unavailable: {exc}", file=sys.stderr)
        broker = None
    registry = CapabilityRegistry(_skills_root(args))
    packages = registry.discover()
    catalog = AnalysisCatalog(
        environment_broker=broker,
        readiness=probe_packages(packages, broker=broker),
        environments=probe_environments(packages, broker=broker),
        capabilities=[
            {
                "id": package.manifest.skill_id,
                "version": package.manifest.version,
                "fingerprint": package.fingerprint,
                "tools": [tool.name for tool in package.manifest.tools],
            }
            for package in packages
        ],
    )
    return build_server(registry, catalog, packages=packages)


def _cmd_mcp(args: argparse.Namespace) -> int:
    from scagent.server import serve_stdio

    # stdio_server points fd 1 at stderr while serving, so stray output cannot corrupt the protocol.
    server = _build_server(args)
    asyncio.run(serve_stdio(server))
    return 0


def _cmd_serve(args: argparse.Namespace) -> int:
    from scagent.server import serve_http

    server = _build_server(args)
    print(f"scagent MCP server at http://{args.host}:{args.port}/mcp", file=sys.stderr)
    serve_http(server, host=args.host, port=args.port)
    return 0


def _add_server_options(parser: argparse.ArgumentParser) -> None:
    _add_skills_root(parser)
    _add_environments_file(parser)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="scagent")
    commands = parser.add_subparsers(dest="command", required=True)

    mcp = commands.add_parser("mcp", help="serve scagent to an MCP client over stdio")
    _add_server_options(mcp)
    mcp.set_defaults(handler=_cmd_mcp)

    serve = commands.add_parser("serve", help="serve scagent over streamable HTTP at /mcp")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8765)
    _add_server_options(serve)
    serve.set_defaults(handler=_cmd_serve)

    session = commands.add_parser("session", help="inspect durable analyses")
    actions = session.add_subparsers(dest="session_command", required=True)

    new = actions.add_parser("new", help="create an analysis")
    new.add_argument("--title", required=True)
    new.add_argument("--sessions-root", required=True, help="the folder to create it in")
    new.set_defaults(handler=_cmd_session_new)

    listing = actions.add_parser("list", help="list analyses")
    _add_sessions_root(listing)
    listing.set_defaults(handler=_cmd_session_list)

    show = actions.add_parser("show", help="show state and events")
    show.add_argument("session_id")
    _add_sessions_root(show)
    show.set_defaults(handler=_cmd_session_show)

    lineage = actions.add_parser(
        "lineage", help="trace how analysis outputs were made, step by step (read-only)"
    )
    lineage.add_argument(
        "targets",
        nargs="*",
        help="output file (figures/, data/, tables/, ... or artifacts/) or execution ID; "
        "omit to trace the analysis's active dataset version",
    )
    lineage.add_argument(
        "--session",
        help="analysis folder or ID (default: the analysis folder above the first target)",
    )
    _add_sessions_root(lineage)
    lineage.set_defaults(handler=_cmd_session_lineage)

    storage = actions.add_parser(
        "storage", help="report artifact storage and what a prune would reclaim (read-only)"
    )
    storage.add_argument(
        "session_id", nargs="?", help="one session; omit to report every session"
    )
    _add_sessions_root(storage)
    storage.set_defaults(handler=_cmd_session_storage)

    fork = actions.add_parser("fork", help="branch an analysis")
    fork.add_argument("session_id")
    fork.add_argument("--title", required=True)
    fork.add_argument("--new-session-id")
    _add_sessions_root(fork)
    fork.set_defaults(handler=_cmd_session_fork)

    setup = commands.add_parser(
        "setup",
        help="build the compute environments this machine needs (run again after upgrading)",
    )
    setup.add_argument(
        "--envs-dir",
        help="where to build them; they take several GB (default: ~/.scagent/envs)",
    )
    setup.add_argument("--cpu", action="store_true", help="build CPU-only runtimes, even with CUDA")
    setup.add_argument(
        "--site",
        metavar="SITE_FILE",
        help="a site file from your group: shared environments and reference model paths",
    )
    setup.add_argument("--pixi", help="the pixi executable (default: found on PATH)")
    setup.add_argument("--dry-run", action="store_true", help="show the plan and stop")
    setup.add_argument(
        "--prune",
        action="store_true",
        help="delete runtime folders this setup no longer uses (not in a folder others share)",
    )
    setup.set_defaults(handler=_cmd_setup)

    capability = commands.add_parser("capability", help="inspect executable skill packages")
    capability_actions = capability.add_subparsers(dest="capability_command", required=True)
    capability_list = capability_actions.add_parser("list")
    _add_skills_root(capability_list)
    capability_list.set_defaults(handler=_cmd_capability_list)
    capability_validate = capability_actions.add_parser("validate")
    _add_skills_root(capability_validate)
    _add_environments_file(capability_validate)
    capability_validate.set_defaults(handler=_cmd_capability_validate)

    doctor = commands.add_parser("doctor", help="run diagnostics")
    doctor_actions = doctor.add_subparsers(dest="doctor_command", required=True)
    doctor_environment = doctor_actions.add_parser(
        "environment", help="verify configured scientific Python and GPU environments"
    )
    _add_environments_file(doctor_environment)
    doctor_environment.set_defaults(handler=_cmd_doctor_environment)
    return parser


def main(argv: list[str] | None = None) -> int:
    _load_environment_files()
    args = _parser().parse_args(argv)
    try:
        return int(args.handler(args))
    except ScagentError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
