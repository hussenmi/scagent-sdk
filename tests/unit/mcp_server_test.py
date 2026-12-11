"""scagent's MCP server, driven by a real MCP client connected in process."""

from __future__ import annotations

import asyncio
import json
import threading
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

import anyio
import mcp_types as types
import pytest
from mcp import Client
from mcp.client.extension import ClientExtension
from mcp.shared.exceptions import MCPError
from pydantic import TypeAdapter

from scagent.capabilities.executor import CapabilityExecutor
from scagent.capabilities.registry import CapabilityRegistry
from scagent.server import AnalysisCatalog, build_server
from scagent.server import app as server_app
from scagent.server.analyses import AnalysisIndex
from scagent.session import AnalysisSession

SKILLS_ROOT = Path(__file__).parents[2] / "skills"
REGISTRY = CapabilityRegistry(SKILLS_ROOT)
PACKAGES = REGISTRY.discover()
ANALYSIS_TOOLS = {
    "start_analysis",
    "list_analyses",
    "open_analysis",
    "get_analysis_state",
    "trace_lineage",
    "read_skill",
    "get_execution",
    "describe_host",
}


class TasksDeclared(ClientExtension):
    identifier = "io.modelcontextprotocol/tasks"


class _Params(types.RequestParams):
    task_id: str | None = None
    uri: str | None = None
    name: str | None = None
    arguments: dict[str, Any] | None = None


class _Request(types.Request):
    params: _Params | None = None


def _run(
    home: Path,
    body: Callable[[Client], Awaitable[Any]],
    *,
    tasks: bool = False,
) -> Any:
    """One conversation: a fresh server whose analysis index lives under ``home``."""

    index = AnalysisIndex(home / "analyses.json")
    catalog = AnalysisCatalog(index, fallback_root=home / "fallback")
    server = build_server(REGISTRY, catalog, packages=PACKAGES)

    async def main() -> Any:
        extensions = [TasksDeclared()] if tasks else []
        async with Client(server, extensions=extensions) as client:
            return await body(client)

    return anyio.run(main)


async def _send(client: Client, method: str, **params: Any) -> dict[str, Any]:
    """A raw request, answered as JSON (task results are not in the SDK's 2026 types)."""

    return await client.session.send_request(
        _Request(method=method, params=_Params(**params)), TypeAdapter(dict[str, Any])
    )


def _text(result: Any) -> str:
    return "\n".join(block.text for block in result.content if block.type == "text")


def _dataset(tmp_path: Path) -> Path:
    """A small HDF5-looking file in its own data folder."""

    dataset = tmp_path / "data" / "sample.h5ad"
    dataset.parent.mkdir(exist_ok=True)
    if not dataset.exists():
        dataset.write_bytes(b"\x89HDF\r\n\x1a\n" + b"data")
    return dataset


def _start(title: str, tmp_path: Path) -> dict[str, str]:
    return {"title": title, "dataset": str(_dataset(tmp_path))}


def _only_session(tmp_path: Path) -> AnalysisSession:
    """The one analysis kept beside the test dataset."""

    beside = _dataset(tmp_path).parent / "scagent"
    (session_dir,) = [path for path in beside.iterdir() if path.is_dir()]
    return AnalysisSession.resume(beside, session_dir.name)


def _slow_execute(seconds: float, *, record: list[str] | None = None) -> Any:
    """Stand-in for the executor: reports one progress line from a thread, then fails slowly."""

    async def execute(self, package, tool, arguments, *, progress=None, execution_id=None):  # type: ignore[no-untyped-def]
        if record is not None:
            record.append(tool.name)
        if progress is not None:
            worker = threading.Thread(target=progress, args=("Epoch 3/10: 30%|###",))
            worker.start()
            worker.join()
        await asyncio.sleep(seconds)
        return {"content": [{"type": "text", "text": f"{tool.name} stopped"}], "is_error": True}

    return execute


def test_every_capability_and_analysis_tool_is_listed_once(tmp_path: Path) -> None:
    async def body(client: Client) -> Any:
        return await client.list_tools()

    listed = [tool.name for tool in _run(tmp_path, body).tools]
    capabilities = [tool.name for package in PACKAGES for tool in package.manifest.tools]

    assert len(listed) == len(set(listed))
    assert set(listed) == set(capabilities) | ANALYSIS_TOOLS


def test_instructions_fit_claude_codes_limit_and_make_no_false_floor_claims(
    tmp_path: Path,
) -> None:
    async def body(client: Client) -> Any:
        return client.instructions

    instructions = _run(tmp_path, body) or ""

    assert len(instructions) < 4096
    assert "get_analysis_state" in instructions
    assert "describe_host" in instructions
    assert "floor-gated" not in instructions


def test_capability_before_any_analysis_is_refused_with_next_step(tmp_path: Path) -> None:
    async def body(client: Client) -> Any:
        return await client.call_tool("inspect_dataset", {"path": str(tmp_path / "x.h5ad")})

    result = _run(tmp_path / "sessions", body)

    assert result.is_error
    assert "start_analysis" in _text(result)


def test_an_analysis_is_kept_beside_its_data(tmp_path: Path) -> None:
    async def start(client: Client) -> Any:
        return await client.call_tool("start_analysis", _start("PBMC", tmp_path))

    started = json.loads(_text(_run(tmp_path / "home", start)))

    assert Path(started["folder"]).parent == _dataset(tmp_path).parent / "scagent"
    events = [event.kind for event in _only_session(tmp_path).store.events()]
    assert "analysis.placed" in events


def test_a_new_conversation_reopens_earlier_work_only_when_asked(tmp_path: Path) -> None:
    home = tmp_path / "home"

    async def start(client: Client) -> Any:
        return await client.call_tool("start_analysis", _start("PBMC", tmp_path))

    started = json.loads(_text(_run(home, start)))

    async def later(client: Client) -> Any:
        before = await client.call_tool("get_analysis_state", {})
        listed = json.loads(_text(await client.call_tool("list_analyses", {})))["analyses"]
        await client.call_tool("open_analysis", {"analysis": started["analysis_id"]})
        after = await client.call_tool("get_analysis_state", {})
        return before, listed, after

    before, listed, after = _run(home, later)

    assert before.is_error and "start_analysis" in _text(before)
    assert [(item["analysis_id"], item["title"], item["open"]) for item in listed] == [
        (started["analysis_id"], "PBMC", False)
    ]
    assert listed[0]["dataset"] == str(_dataset(tmp_path).resolve())
    assert not after.is_error and started["analysis_id"] in _text(after)


def test_an_analysis_folder_can_be_opened_by_path(tmp_path: Path) -> None:
    async def start(client: Client) -> Any:
        return await client.call_tool("start_analysis", _start("PBMC", tmp_path))

    started = json.loads(_text(_run(tmp_path / "first-home", start)))

    async def open_by_path(client: Client) -> Any:
        opened = await client.call_tool("open_analysis", {"analysis": started["folder"]})
        listed = json.loads(_text(await client.call_tool("list_analyses", {})))["analyses"]
        return opened, listed

    opened, listed = _run(tmp_path / "other-home", open_by_path)

    assert not opened.is_error, _text(opened)
    assert [item["open"] for item in listed] == [True]


def test_read_only_data_falls_back_to_the_home(tmp_path: Path) -> None:
    data_folder = _dataset(tmp_path).parent
    data_folder.chmod(0o555)
    try:

        async def start(client: Client) -> Any:
            return await client.call_tool("start_analysis", _start("PBMC", tmp_path))

        started = json.loads(_text(_run(tmp_path / "home", start)))
    finally:
        data_folder.chmod(0o755)

    assert Path(started["folder"]).parent == tmp_path / "home" / "fallback"
    assert not (data_folder / "scagent").exists()


def test_capability_call_is_executed_and_committed(tmp_path: Path) -> None:
    sessions = tmp_path / "sessions"
    dataset = tmp_path / "sample.h5ad"
    dataset.write_bytes(b"\x89HDF\r\n\x1a\n" + b"data")

    async def body(client: Client) -> Any:
        await client.call_tool("start_analysis", _start("inspect", tmp_path))
        return await client.call_tool(
            "inspect_dataset", {"path": str(dataset), "hash_mode": "full"}
        )

    result = _run(sessions, body)

    assert not result.is_error, _text(result)
    envelope = json.loads(result.content[0].text)
    session = _only_session(tmp_path)
    assert session.store.state.facts["dataset"]["format"]["byte_signature"] == "hdf5"
    assert envelope["scagent_execution_id"] in session.store.state.artifacts
    kinds = [event.kind for event in session.store.events()]
    assert kinds[-2:] == ["capability.result_staged", "capability.result_committed"]


def test_trace_lineage_explains_the_open_analysis_without_changing_it(tmp_path: Path) -> None:
    dataset = tmp_path / "sample.h5ad"
    dataset.write_bytes(b"\x89HDF\r\n\x1a\n" + b"data")

    async def body(client: Client) -> Any:
        closed = await client.call_tool("trace_lineage", {})
        await client.call_tool("start_analysis", _start("trace", tmp_path))
        inspected = await client.call_tool(
            "inspect_dataset", {"path": str(dataset), "hash_mode": "full"}
        )
        execution_id = json.loads(inspected.content[0].text)["scagent_execution_id"]
        by_id = await client.call_tool("trace_lineage", {"targets": [execution_id]})
        default = await client.call_tool("trace_lineage", {})
        unknown = await client.call_tool("trace_lineage", {"targets": ["figures/none.png"]})
        return closed, execution_id, by_id, default, unknown

    closed, execution_id, by_id, default, unknown = _run(tmp_path / "sessions", body)

    assert closed.is_error
    assert not by_id.is_error, _text(by_id)
    assert f"1. inspect_dataset [{execution_id[:8]}]" in _text(by_id)
    assert f"Source data: {dataset}" in _text(by_id)
    # Nothing has made a dataset version yet, so there is no default to trace.
    assert default.is_error and "no dataset version yet" in _text(default)
    assert unknown.is_error and "is not a step or file" in _text(unknown)
    kinds = [event.kind for event in _only_session(tmp_path).store.events()]
    assert kinds[-1] == "capability.result_committed"


def test_declared_floor_refuses_the_call_and_commits_nothing(tmp_path: Path) -> None:
    sessions = tmp_path / "sessions"

    async def body(client: Client) -> Any:
        await client.call_tool("start_analysis", _start("floors", tmp_path))
        return await client.call_tool(
            "remove_ambient_background", {"path": str(tmp_path / "raw_feature_bc_matrix.h5")}
        )

    result = _run(sessions, body)

    assert result.is_error
    assert "scientific floor denied execution" in _text(result)
    assert _only_session(tmp_path).store.state.artifacts == {}


def test_skills_are_served_three_ways_from_the_same_files(tmp_path: Path) -> None:
    async def body(client: Client) -> Any:
        listed = await _send(client, "skills/list")
        got = await _send(client, "skills/get", uri="skill://single-cell-qc/SKILL.md")
        resources = await client.list_resources()
        read = await client.read_resource("skill://single-cell-qc/SKILL.md")
        tool = await client.call_tool("read_skill", {"skill": "single-cell-qc"})
        escape = await client.call_tool(
            "read_skill", {"skill": "single-cell-qc", "path": "../cluster-qc/SKILL.md"}
        )
        script = await client.call_tool(
            "read_skill", {"skill": "single-cell-qc", "path": "scripts/qc.py"}
        )
        return listed, got, resources, read, tool, escape, script

    listed, got, resources, read, tool, escape, script = _run(tmp_path, body)

    names = {entry["frontmatter"]["name"] for entry in listed["skills"]}
    assert names == {skill.name for skill in REGISTRY.skills()}
    assert got["skill"]["uri"] == "skill://single-cell-qc/SKILL.md"
    assert all(item["digest"].startswith("sha256:") for item in got["skill"]["resources"])
    uris = {str(resource.uri) for resource in resources.resources}
    assert "skill://single-cell-qc/SKILL.md" in uris
    assert not any("/scripts/" in uri for uri in uris)
    on_disk = (SKILLS_ROOT / "single-cell-qc" / "SKILL.md").read_text(encoding="utf-8")
    assert read.contents[0].text == on_disk
    assert _text(tool) == on_disk
    assert escape.is_error
    assert script.is_error


def test_fast_call_with_tasks_declared_is_answered_directly(tmp_path: Path) -> None:
    dataset = tmp_path / "sample.h5ad"
    dataset.write_bytes(b"\x89HDF\r\n\x1a\n" + b"data")

    async def body(client: Client) -> Any:
        await client.call_tool("start_analysis", _start("fast", tmp_path))
        return await _send(
            client, "tools/call", name="inspect_dataset", arguments={"path": str(dataset)}
        )

    answer = _run(tmp_path / "sessions", body, tasks=True)

    assert answer.get("resultType", "complete") == "complete"
    assert answer["content"][0]["type"] == "text"


def test_slow_call_becomes_a_task_whose_end_is_the_answer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(CapabilityExecutor, "execute", _slow_execute(0.6))
    monkeypatch.setattr(server_app, "TASK_WAIT_SECONDS", 0.1)

    async def body(client: Client) -> Any:
        await client.call_tool("start_analysis", _start("tasks", tmp_path))
        made = await _send(client, "tools/call", name="train_scvi_latent", arguments={})
        first = await _send(client, "tasks/get", task_id=made["taskId"])
        await anyio.sleep(0.8)
        last = await _send(client, "tasks/get", task_id=made["taskId"])
        return made, first, last

    made, first, last = _run(tmp_path / "sessions", body, tasks=True)

    assert made["resultType"] == "task"
    assert made["status"] == "working"
    assert first["status"] == "working"
    assert first["statusMessage"].startswith("Epoch 3/10")
    assert last["status"] == "completed"
    assert last["result"]["isError"] is True
    assert last["result"]["content"][0]["text"] == "train_scvi_latent stopped"


def test_tasks_methods_require_the_extension(tmp_path: Path) -> None:
    async def body(client: Client) -> Any:
        with pytest.raises(MCPError) as raised:
            await _send(client, "tasks/get", task_id="anything")
        return raised.value

    error = _run(tmp_path, body)

    assert error.error.code == -32021


def test_without_tasks_a_slow_call_returns_a_handle_to_follow(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(CapabilityExecutor, "execute", _slow_execute(0.6))
    monkeypatch.setattr(server_app, "INLINE_WAIT_SECONDS", 0.1)
    progress: list[str | None] = []

    async def on_progress(value: float, total: float | None, message: str | None) -> None:
        progress.append(message)

    async def body(client: Client) -> Any:
        await client.call_tool("start_analysis", _start("handle", tmp_path))
        first = await client.call_tool("train_scvi_latent", {}, progress_callback=on_progress)
        handle = json.loads(_text(first))
        final = await client.call_tool(
            "get_execution", {"execution_id": handle["execution_id"], "wait_seconds": 5}
        )
        return handle, final

    handle, final = _run(tmp_path / "sessions", body)

    assert handle["status"] == "running"
    assert handle["latest"].startswith("Epoch 3/10")
    assert progress == ["Epoch 3/10: 30%|###"]
    assert final.is_error
    assert _text(final) == "train_scvi_latent stopped"


def test_version_changing_calls_cannot_overlap(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    started: list[str] = []
    monkeypatch.setattr(CapabilityExecutor, "execute", _slow_execute(0.6, record=started))
    monkeypatch.setattr(server_app, "INLINE_WAIT_SECONDS", 0.1)

    async def body(client: Client) -> Any:
        await client.call_tool("start_analysis", _start("overlap", tmp_path))
        await client.call_tool("train_scvi_latent", {})
        blocked = await client.call_tool("compute_single_cell_pca", {})
        await client.call_tool("compute_single_cell_pca", {"branch_from": "some-version"})
        return blocked

    blocked = _run(tmp_path / "sessions", body)

    assert blocked.is_error
    assert "train_scvi_latent is still running" in _text(blocked)
    assert started == ["train_scvi_latent", "compute_single_cell_pca"]
