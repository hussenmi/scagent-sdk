"""scagent as one MCP server, usable from any MCP client.

Every capability declared by a skill becomes a tool. A call goes to the capability executor, which
checks the tool's declared floors, runs it in its environment and stages the result; the server
commits it once the call has succeeded. Nothing depends on a particular client: the same
guarantees hold in Claude Code, Codex, OpenCode, or anything else that speaks MCP. Clients that
support the skills and tasks extensions get them; every other client gets the same guidance through
``read_skill`` and the same long-running work through ``get_execution``.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
from importlib.resources import files
from typing import Any
from uuid import uuid4

import mcp_types as types
from mcp.server.lowlevel import Server
from mcp.shared.exceptions import MCPError

from scagent import __version__
from scagent.capabilities.manifest import CapabilityTool
from scagent.capabilities.readiness import render_readiness_block
from scagent.capabilities.registry import CapabilityRegistry, SkillPackage
from scagent.errors import ScagentError
from scagent.server import skills as served_skills
from scagent.server.analyses import AnalysisCatalog, NoOpenAnalysis
from scagent.server.executions import (
    TASKS_EXTENSION,
    Execution,
    ExecutionBoard,
    declared_extensions,
    wants_tasks,
)
from scagent.state.trace import render_lineage

SERVER_NAME = "scagent"
log = logging.getLogger("scagent.server")
# How long a call is waited on before it is handed back as a task (clients with the tasks
# extension) or as an execution id (all others, whose tool-call timeouts are often about a minute).
TASK_WAIT_SECONDS = float(os.environ.get("SCAGENT_TASK_WAIT_SECONDS", "5"))
INLINE_WAIT_SECONDS = float(os.environ.get("SCAGENT_INLINE_WAIT_SECONDS", "45"))
MAX_GET_EXECUTION_WAIT = 45
# Inline results stay under 48 KiB; a longer trace drops settings, then its oldest steps.
MAX_TRACE_CHARS = 40_000

_NO_ARGUMENTS: dict[str, Any] = {"type": "object", "properties": {}, "additionalProperties": False}


def _analysis_tools(skill_names: list[str]) -> list[types.Tool]:
    return [
        types.Tool(
            name="start_analysis",
            description=(
                "Start a new analysis of a dataset and make it this conversation's open analysis. "
                "It is kept beside the data, in a scagent/ folder next to the dataset. To continue "
                "earlier work use list_analyses and open_analysis instead."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Short human-readable title."},
                    "dataset": {
                        "type": "string",
                        "description": "Path to the dataset file or folder this analysis is about.",
                    },
                },
                "required": ["title", "dataset"],
                "additionalProperties": False,
            },
        ),
        types.Tool(
            name="list_analyses",
            description=(
                "List every known analysis, wherever its data is, most recent first: its "
                "dataset, folder, and whether it is open in this conversation."
            ),
            input_schema=_NO_ARGUMENTS,
        ),
        types.Tool(
            name="open_analysis",
            description=(
                "Open an existing analysis so later tool calls continue it. This switches between "
                "analyses, not between dataset versions inside one analysis."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "analysis": {
                        "type": "string",
                        "description": "An analysis_id from list_analyses, or an analysis folder.",
                    }
                },
                "required": ["analysis"],
                "additionalProperties": False,
            },
        ),
        types.Tool(
            name="get_analysis_state",
            description=(
                "Recorded state of the open analysis: dataset, facts, decisions, artifact index, "
                "and authoritative file paths. Call it at the start of a conversation that "
                "continues earlier work instead of repeating completed steps."
            ),
            input_schema=_NO_ARGUMENTS,
        ),
        types.Tool(
            name="trace_lineage",
            description=(
                "How outputs of the open analysis were made: every step from the source data to "
                "them, oldest first, with each step's inputs, settings, skill and package "
                "versions, and the QC reviews and decisions recorded on the way. Read-only. Use "
                "it to explain a figure, table or dataset, or to write a methods section, instead "
                "of reading result files."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "targets": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": (
                            "Output files (as tool results or the analysis's figures/, data/, "
                            "tables/ folders name them) or execution IDs. Omit to trace the "
                            "active dataset version."
                        ),
                    }
                },
                "additionalProperties": False,
            },
        ),
        types.Tool(
            name="read_skill",
            description=(
                "Read a skill's scientific guidance (SKILL.md by default) or one of its "
                "references. Read the relevant skill before choosing a method or interpreting a "
                "result."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "skill": {"type": "string", "enum": skill_names},
                    "path": {
                        "type": "string",
                        "description": "File inside the skill, e.g. references/thresholds.md.",
                        "default": "SKILL.md",
                    },
                },
                "required": ["skill"],
                "additionalProperties": False,
            },
        ),
        types.Tool(
            name="get_execution",
            description=(
                "Follow a step that is still running: waits up to wait_seconds, then returns its "
                "result if it has finished or its latest status if not."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "execution_id": {"type": "string"},
                    "wait_seconds": {
                        "type": "integer",
                        "minimum": 0,
                        "maximum": MAX_GET_EXECUTION_WAIT,
                        "default": 30,
                    },
                },
                "required": ["execution_id"],
                "additionalProperties": False,
            },
        ),
        types.Tool(
            name="describe_host",
            description=(
                "Full inventory of what this host can run: every compute environment and the "
                "reference models and credentials each skill has (for example the cached "
                "CellTypist classifiers). Use instead of searching the filesystem."
            ),
            input_schema=_NO_ARGUMENTS,
        ),
    ]


def base_instructions() -> str:
    return (files("scagent.server") / "instructions.md").read_text(encoding="utf-8")


def host_summary(catalog: AnalysisCatalog) -> str:
    """A few lines on what this host can run; ``describe_host`` has the rest."""

    lines = ["## This host", ""]
    if catalog.environments:
        ready = [env.name for env in catalog.environments if env.status == "ready"]
        if ready:
            lines.append(f"- Compute ready: {', '.join(ready)}.")
        lines.extend(
            f"- Compute {env.name}: {env.status.upper()}: {env.summary}"
            for env in catalog.environments
            if env.status != "ready"
        )
    else:
        lines.append(
            "- Compute environments are not set up on this machine, so only in-process tools can "
            "run. The user can set them up by running `scagent setup` in a terminal."
        )
    lines.extend(
        f"- {report.skill_id}: {report.status.upper()}: {report.summary}"
        for report in catalog.readiness
    )
    return "\n".join(lines)


def render_instructions(catalog: AnalysisCatalog) -> str:
    return base_instructions().strip() + "\n\n" + host_summary(catalog)


def _text(value: str, *, error: bool = False) -> types.CallToolResult:
    block = types.TextContent(type="text", text=value)
    return types.CallToolResult(content=[block], is_error=error)


def _json(value: Any) -> types.CallToolResult:
    return _text(json.dumps(value, indent=2, sort_keys=True, default=str))


def _content(items: list[dict[str, Any]]) -> list[types.ContentBlock]:
    blocks: list[types.ContentBlock] = []
    for item in items:
        if item.get("type") == "image":
            blocks.append(
                types.ImageContent(
                    type="image", data=str(item["data"]), mime_type=str(item["mimeType"])
                )
            )
        else:
            blocks.append(types.TextContent(type="text", text=str(item.get("text", ""))))
    return blocks


def _still_running(execution: Execution) -> types.CallToolResult:
    return _json(
        {
            "status": "running",
            "tool": execution.tool_name,
            "execution_id": execution.execution_id,
            "latest": execution.status_message,
            "next": "Call get_execution with this execution_id to wait for the result.",
        }
    )


class ScagentServer:
    """The tool table and the handlers that serve it."""

    def __init__(
        self,
        registry: CapabilityRegistry,
        catalog: AnalysisCatalog,
        *,
        packages: tuple[SkillPackage, ...] | None = None,
    ):
        self.registry = registry
        self.catalog = catalog
        self.skills = served_skills.SkillCatalog(registry)
        self.board = ExecutionBoard()
        self._client_logged = False
        packages = registry.discover() if packages is None else packages
        self.analysis_tools = _analysis_tools(self.skills.names())
        reserved = {tool.name for tool in self.analysis_tools}
        self.capabilities: dict[str, tuple[SkillPackage, CapabilityTool]] = {}
        for package in packages:
            for spec in package.manifest.tools:
                if spec.name in reserved or spec.name in self.capabilities:
                    raise ScagentError(
                        f"tool name {spec.name!r} in skill {package.manifest.skill_id!r} is "
                        "already used by another tool"
                    )
                self.capabilities[spec.name] = (package, spec)
        self.tool_table = self.analysis_tools + [
            types.Tool(name=spec.name, description=spec.description, input_schema=spec.input_schema)
            for _package, spec in self.capabilities.values()
        ]

    # ------------------------------------------------------------------ tools

    async def list_tools(self, _ctx: Any, _params: Any) -> types.ListToolsResult:
        return types.ListToolsResult(tools=self.tool_table)

    async def call_tool(self, ctx: Any, params: Any) -> Any:
        name, arguments = params.name, dict(params.arguments or {})
        if not self._client_logged:
            self._client_logged = True
            log.info("client extensions declared: %s", sorted(declared_extensions(ctx)) or "none")
        try:
            if name in self.capabilities:
                return await self._run_capability(ctx, name, arguments)
            if name == "get_execution":
                return await self._get_execution(arguments)
            return self._analysis_tool(name, arguments)
        except NoOpenAnalysis as exc:
            return _text(str(exc), error=True)
        except (ScagentError, KeyError) as exc:
            message = exc.args[0] if isinstance(exc, KeyError) and exc.args else str(exc)
            return _text(f"{name} failed: {message}", error=True)

    def _analysis_tool(self, name: str, arguments: dict[str, Any]) -> types.CallToolResult:
        catalog = self.catalog
        if name == "start_analysis":
            session = catalog.start(str(arguments["title"]), str(arguments["dataset"]))
            return _json(
                {
                    "analysis_id": session.session_id,
                    "folder": str(session.directory),
                    "open": True,
                }
            )
        if name == "list_analyses":
            return _json({"analyses": catalog.list()})
        if name == "open_analysis":
            return _text(catalog.open(str(arguments["analysis"])).handoff())
        if name == "get_analysis_state":
            return _text(catalog.current()[0].handoff())
        if name == "trace_lineage":
            session = catalog.current()[0]
            state = session.store.state
            targets = [str(item) for item in arguments.get("targets") or []]
            return _text(
                render_lineage(
                    targets,
                    session.directory,
                    state={"artifacts": state.artifacts, "lineage": state.lineage},
                    max_chars=MAX_TRACE_CHARS,
                )
            )
        if name == "read_skill":
            text, _mime = self.skills.read(
                str(arguments["skill"]), str(arguments.get("path") or "SKILL.md")
            )
            return _text(text)
        if name == "describe_host":
            reports = render_readiness_block(catalog.readiness, catalog.environments)
            return _text(reports or "No readiness information was probed on this host.")
        raise ScagentError(f"unknown tool {name!r}")

    async def _run_capability(self, ctx: Any, name: str, arguments: dict[str, Any]) -> Any:
        package, spec = self.capabilities[name]
        session, executor = self.catalog.current()
        advances_version = spec.primary_matrix_output is not None and not arguments.get(
            "branch_from"
        )
        if advances_version:
            running = self.board.running_version_change(session.session_id)
            if running is not None:
                return _text(
                    f"{running.tool_name} is still running and will produce the next dataset "
                    f"version, so {name} would start from a version about to be replaced. Wait "
                    f"for it with get_execution (execution_id {running.execution_id}), or pass "
                    "branch_from to record this as a separate alternative.",
                    error=True,
                )

        execution_id = str(uuid4())
        loop = asyncio.get_running_loop()
        holder: dict[str, Execution] = {}
        reported = 0

        def progress(text: str) -> None:
            # Called from the compute worker's reader thread.
            nonlocal reported
            execution = holder.get("execution")
            message = text.strip()[-300:]
            if execution is None or not message:
                return
            execution.status_message = message
            if not execution.as_task:  # the tasks spec forbids progress notifications on tasks
                reported += 1
                asyncio.run_coroutine_threadsafe(
                    ctx.session.report_progress(float(reported), None, message), loop
                )

        def blocking() -> dict[str, Any]:
            response: dict[str, Any] = asyncio.run(
                executor.execute(
                    package, spec, arguments, progress=progress, execution_id=execution_id
                )
            )
            if not response.get("is_error"):
                executor.commit(execution_id)
            return response

        async def work() -> types.CallToolResult:
            try:
                response = await asyncio.to_thread(blocking)
            except Exception as exc:  # a commit or worker failure the executor did not envelope
                return _text(f"{name} failed: {type(exc).__name__}: {exc}", error=True)
            return types.CallToolResult(
                content=_content(response.get("content") or []),
                is_error=bool(response.get("is_error")),
            )

        broker = self.catalog.environment_broker
        execution = self.board.start(
            execution_id=execution_id,
            tool_name=name,
            analysis_id=session.session_id,
            advances_version=advances_version,
            work=work(),
            cancel=(lambda: broker.cancel(execution_id)) if broker else (lambda: False),
        )
        holder["execution"] = execution
        as_task = wants_tasks(ctx)
        if await self.board.wait(execution, TASK_WAIT_SECONDS if as_task else INLINE_WAIT_SECONDS):
            return execution.result()
        if as_task:
            execution.as_task = True
            log.info("%s is running as task %s", name, execution_id)
            return {"resultType": "task", **execution.task()}
        log.info("%s is still running; returned execution id %s", name, execution_id)
        return _still_running(execution)

    async def _get_execution(self, arguments: dict[str, Any]) -> types.CallToolResult:
        execution = self.board.get(str(arguments["execution_id"]))
        if execution is None:
            raise ScagentError(
                "no running or recent step has that execution_id in this server; "
                "get_analysis_state shows what was committed"
            )
        wait = min(int(arguments.get("wait_seconds", 30)), MAX_GET_EXECUTION_WAIT)
        if await self.board.wait(execution, wait):
            return execution.result()
        return _still_running(execution)

    # ------------------------------------------------------------------ tasks extension

    def _task_for(self, ctx: Any, task_id: str) -> Execution:
        if not wants_tasks(ctx):
            raise MCPError(
                code=-32021,
                message="Missing required client capability",
                data={"requiredCapabilities": {"extensions": {TASKS_EXTENSION: {}}}},
            )
        execution = self.board.get(task_id)
        if execution is None or not execution.as_task:
            raise MCPError(code=-32602, message="Failed to retrieve task: Task not found")
        return execution

    async def get_task(self, ctx: Any, params: Any) -> dict[str, Any]:
        task = self._task_for(ctx, params.task_id).task()
        log.info("client polled task %s: %s", params.task_id, task["status"])
        return {"resultType": "complete", **task}

    async def cancel_task(self, ctx: Any, params: Any) -> dict[str, Any]:
        execution = self._task_for(ctx, params.task_id)
        if not execution.done:
            # Cooperative: compute in a worker process is stopped and the call ends as an
            # error saying so; in-process work runs to completion.
            execution.cancel()
        return {"resultType": "complete"}

    async def update_task(self, ctx: Any, params: Any) -> dict[str, Any]:
        self._task_for(ctx, params.task_id)  # no task asks for input yet
        return {"resultType": "complete"}

    # ------------------------------------------------------------------ skills extension

    async def list_resources(self, _ctx: Any, _params: Any) -> types.ListResourcesResult:
        log.info("client listed resources")
        return types.ListResourcesResult(
            resources=[
                types.Resource(name=name, uri=address, description=description, mime_type=mime)
                for name, address, description, mime in self.skills.resources()
            ]
        )

    async def read_resource(self, _ctx: Any, params: Any) -> types.ReadResourceResult:
        found = self.skills.resolve(str(params.uri))
        if found is None:
            raise MCPError(code=-32602, message=f"no resource {params.uri}")
        text, mime = self.skills.read(*found)
        return types.ReadResourceResult(
            contents=[types.TextResourceContents(uri=str(params.uri), mime_type=mime, text=text)]
        )

    async def list_skills(self, _ctx: Any, _params: Any) -> Any:
        log.info("client listed skills")
        return _SkillsList(skills=[self.skills.entry(name) for name in self.skills.names()])

    async def get_skill(self, _ctx: Any, params: Any) -> Any:
        found = self.skills.resolve(str(params.uri))
        if found is None or found[1] != "SKILL.md":
            raise MCPError(code=-32602, message=f"no skill at {params.uri}")
        log.info("client loaded skill %s", found[0])
        return _SkillsGet(skill=self.skills.entry(found[0]))


class _Cached(types.Result):
    result_type: str = "complete"
    ttl_ms: int = served_skills.TTL_MS
    cache_scope: str = "public"


class _SkillsList(_Cached):
    skills: list[dict[str, Any]]
    next_cursor: str | None = None


class _SkillsGet(_Cached):
    skill: dict[str, Any]


class _UriParams(types.RequestParams):
    uri: str


class _TaskParams(types.RequestParams):
    task_id: str
    input_responses: dict[str, Any] | None = None


def build_server(
    registry: CapabilityRegistry,
    catalog: AnalysisCatalog,
    *,
    packages: tuple[SkillPackage, ...] | None = None,
) -> Server[Any]:
    handlers = ScagentServer(registry, catalog, packages=packages)
    server: Server[Any] = Server(
        SERVER_NAME,
        version=__version__,
        instructions=render_instructions(catalog),
        on_list_tools=handlers.list_tools,
        on_call_tool=handlers.call_tool,
        on_list_resources=handlers.list_resources,
        on_read_resource=handlers.read_resource,
    )
    server.extensions[served_skills.EXTENSION] = {}
    server.add_request_handler("skills/list", types.PaginatedRequestParams, handlers.list_skills)
    server.add_request_handler("skills/get", _UriParams, handlers.get_skill)
    server.extensions[TASKS_EXTENSION] = {}
    server.add_request_handler("tasks/get", _TaskParams, handlers.get_task)
    server.add_request_handler("tasks/cancel", _TaskParams, handlers.cancel_task)
    server.add_request_handler("tasks/update", _TaskParams, handlers.update_task)
    return server


async def serve_stdio(server: Server[Any]) -> None:
    from mcp.server.stdio import stdio_server

    async with stdio_server() as (read, write):
        await server.run(read, write, server.create_initialization_options())


def serve_http(server: Server[Any], *, host: str, port: int) -> None:
    import uvicorn

    uvicorn.run(server.streamable_http_app(), host=host, port=port, log_level="warning")
