"""Trace how outputs of an analysis were made, as compact text for a reader or another agent.

Every committed capability result is a step. A step that read a dataset version records the
execution that produced it (``lineage.resolved_input_execution_id``); that recorded parent is the
link this trace follows first. Older results and steps that record no input are linked through the
analysis files their arguments name (custom code, shell commands, explicit paths), and read-only
steps through the dataset version that was active when they ran. Walking those links upstream from
the requested outputs gives every step they depend on, oldest first.

Read-only steps that recorded evidence or a decision about a dataset version on that path (a QC
review, a batch decision, cluster QC) are listed under that version: they are part of why the
analysis went the way it did, even though no file of theirs was read later.

Reading never changes the analysis. The command line reads the checkpoint without opening the
session; the server passes the open analysis's live state.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from scagent.errors import ScagentError, SessionNotFoundError
from scagent.output_view import OUTPUT_DIRECTORIES
from scagent.state.lineage import active_head, ancestry
from scagent.state.retention import read_state_without_opening

ARTIFACTS_ROOT = "artifacts/capabilities"
VIEW_INDEX = "outputs.json"
_STOP = r"[^\s\"'`)\]},;:<>|]"
# A committed artifact path anywhere in a string, including one recorded at the analysis's
# original location before it was copied or moved: only the artifacts/ tail is kept.
ARTIFACT_PATH = re.compile(rf"{ARTIFACTS_ROOT}/{_STOP}+")
# A file in the derived output view (figures/x.png, data/final.h5ad), which links into artifacts/.
VIEW_PATH = re.compile(
    rf"(?<![\w.-])(?:{'|'.join(map(re.escape, OUTPUT_DIRECTORIES))})/{_STOP}+"
)
# One path, absolute or relative, made only of characters paths use (no quotes, brackets or
# spaces), so a line of code or a command is never mistaken for one.
PATH_LIKE = re.compile(r"~?/?[\w.@+=,-]+(?:/[\w.@+=,-]*)*/?")
SHORT_ID = re.compile(r"(?<![0-9a-f])[0-9a-f]{8}(?![0-9a-f])")
MAX_PARAM_CHARS = 80
MAX_PATH_CHARS = 4096
MAX_OUTPUT_NAMES = 10
MAX_EVIDENCE_CHARS = 240
SCRIPT_SUFFIXES = frozenset({".py", ".r", ".sh"})


class LineageTargetError(ScagentError):
    """A requested target is not a step, artifact or output file of this analysis."""


@dataclass(frozen=True)
class Input:
    """What a step read: a file another step wrote, or a file outside the analysis."""

    path: str
    step: str | None = None
    # Found inside code or a shell command rather than given as the input itself.
    inferred: bool = False


@dataclass(frozen=True)
class Step:
    id: str
    record: Mapping[str, Any]
    inputs: tuple[Input, ...]
    outputs: tuple[str, ...]
    # How the inputs are known: recorded (by the executor), named in arguments (a path the step
    # was given, or files its code or command reads), active version (a read-only step that
    # recorded no input) or none.
    link: str
    # The dataset version a read-only step examined, when it recorded no input of its own.
    subject: str | None = None
    revision: int = 0

    @property
    def tool(self) -> str:
        return str(self.record.get("tool_name") or "unknown step")

    @property
    def parents(self) -> list[str]:
        found = [item.step for item in self.inputs if item.step is not None]
        if not found and self.subject is not None:
            found.append(self.subject)
        return list(dict.fromkeys(found))


@dataclass
class Trace:
    labels: list[str]  # what the heading calls the traced outputs
    resolved: list[str]  # the step each label names
    order: list[str]
    evidence: dict[str, list[str]] = field(default_factory=dict)


def _string(value: Any) -> str | None:
    return value if isinstance(value, str) and value else None


def _strings(value: Any) -> Iterator[str]:
    """Every string inside a JSON-like value."""

    if isinstance(value, str):
        yield value
    elif isinstance(value, Mapping):
        for item in value.values():
            yield from _strings(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _strings(item)


def _is_path(text: str) -> bool:
    """Whether a whole argument value is one path (as opposed to code or a command)."""

    if not text or len(text) > MAX_PATH_CHARS or any(c in text for c in "\n\r\0"):
        return False
    if "/" in text and PATH_LIKE.fullmatch(text):
        return True
    # An absolute path with spaces counts only if it exists, so a command is never one.
    try:
        return text.startswith(("/", "~")) and Path(text).expanduser().exists()
    except OSError:
        return False


def _one_line(value: Any) -> str:
    return " ".join(str(value or "").split())


def _revision(record: Mapping[str, Any]) -> int:
    value = record.get("input_state_revision")
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


class AnalysisLineage:
    """The committed steps of one analysis, indexed for tracing."""

    def __init__(self, state: Mapping[str, Any], session_dir: Path):
        self.session_dir = session_dir.resolve()
        self._results: dict[str, Mapping[str, Any]] = {}
        artifacts = state.get("artifacts")
        self.records: dict[str, Mapping[str, Any]] = {
            str(step_id): record
            for step_id, record in (artifacts.items() if isinstance(artifacts, Mapping) else [])
            if isinstance(record, Mapping)
        }
        lineage = state.get("lineage")
        self.lineage: Mapping[str, Any] = lineage if isinstance(lineage, Mapping) else {}
        nodes = self.lineage.get("nodes")
        self.versions: set[str] = set(nodes) if isinstance(nodes, Mapping) else set()
        # Output file or artifact folder (relative to the analysis) -> the step that wrote it.
        self.producer: dict[str, str] = {}
        for step_id, record in self.records.items():
            folder = _string(record.get("path"))
            if folder is None:
                continue
            self.producer[folder.rstrip("/")] = step_id
            for name in self._file_names(record):
                self.producer[f"{folder.rstrip('/')}/{name}"] = step_id
        self.view_paths = self._read_view_index()
        self.steps = {
            step_id: self._read(step_id, record) for step_id, record in self.records.items()
        }

    def _read_view_index(self) -> dict[str, str]:
        """Output-view name -> artifact path, from outputs.json, for links that are missing.

        A copied analysis can lose its figures/ and data/ links; the index still says where each
        name pointed.
        """

        try:
            index = json.loads((self.session_dir / VIEW_INDEX).read_text("utf-8"))
        except (OSError, ValueError):
            return {}
        if not isinstance(index, Mapping):
            return {}
        entries: list[Any] = []
        categories = index.get("categories")
        if isinstance(categories, Mapping):
            for group in categories.values():
                entries += group if isinstance(group, list) else []
        aliases = index.get("aliases")
        entries += aliases if isinstance(aliases, list) else []
        found: dict[str, str] = {}
        for entry in entries:
            if not isinstance(entry, Mapping):
                continue
            view, canonical = _string(entry.get("view_path")), _string(entry.get("canonical_path"))
            if view is not None and canonical is not None:
                found[view.strip("/")] = canonical.strip("/")
        return found

    @staticmethod
    def _file_names(record: Mapping[str, Any]) -> list[str]:
        files = record.get("files")
        names = [
            _string(item.get("relative_path"))
            for item in (files if isinstance(files, list) else [])
            if isinstance(item, Mapping)
        ]
        return [name for name in names if name is not None]

    # --- paths -------------------------------------------------------------------------------

    def relative(self, path: str) -> str | None:
        """The analysis-relative form of a path into this analysis, or None for any other file.

        Output-view links are followed to the artifact they point at. A recorded path from the
        analysis's original location (before it was copied) keeps its artifacts/ tail.
        """

        match = ARTIFACT_PATH.search(path)
        if path and len(path) <= MAX_PATH_CHARS and not any(c in path for c in "\n\r\0"):
            lexical: Path | None
            resolved: Path | None
            try:
                candidate = Path(path).expanduser()
                if not candidate.is_absolute():
                    # Relative to the analysis folder first, then to where the command was run.
                    inside = self.session_dir / candidate
                    if inside.exists() or not candidate.exists():
                        candidate = inside
                lexical = Path(os.path.normpath(candidate.absolute()))
                resolved = lexical.resolve()
            except (OSError, RuntimeError, ValueError):
                lexical = resolved = None
            for found in (resolved, lexical):
                if found is None or not found.is_relative_to(self.session_dir):
                    continue
                relative = found.relative_to(self.session_dir).as_posix()
                if found is resolved or relative in self.view_paths:
                    return self.view_paths.get(relative, relative)
            # A link that points outside (a hand-made absolute link, or into the analysis's
            # original location) still names an artifact by its tail.
            if resolved is not None:
                match = ARTIFACT_PATH.search(resolved.as_posix()) or match
        return match.group(0).rstrip("/.") if match else None

    def producer_of(self, path: str) -> str | None:
        """The step that wrote ``path`` (a file, a folder it wrote, or a file inside a store)."""

        relative = self.relative(path)
        if relative is None:
            return None
        current = Path(relative)
        while current.parts:
            step_id = self.producer.get(current.as_posix())
            if step_id is not None:
                return step_id
            current = current.parent
        return None

    def _referenced(self, record: Mapping[str, Any], own: str) -> list[Input]:
        """Files of this analysis, and outside files, that a step's arguments name."""

        found: dict[str, Input] = {}
        for text in _strings(record.get("arguments")):
            if _is_path(text):
                # The argument is itself a path: a named input, never one inferred from code.
                producer = self.producer_of(text)
                if producer is not None and producer != own:
                    relative = self.relative(text) or text
                    found[relative] = Input(relative, producer)
                elif producer is None and text.startswith(("/", "~")):
                    if self.relative(text) is None:
                        found.setdefault(text, Input(text))
                continue
            candidates = [match.group(0) for match in ARTIFACT_PATH.finditer(text)]
            candidates += [match.group(0) for match in VIEW_PATH.finditer(text)]
            for candidate in candidates:
                producer = self.producer_of(candidate)
                if producer is not None and producer != own:
                    relative = self.relative(candidate) or candidate
                    found.setdefault(relative, Input(relative, producer, inferred=True))
        return list(found.values())

    # --- steps -------------------------------------------------------------------------------

    def _read(self, step_id: str, record: Mapping[str, Any]) -> Step:
        lineage = record.get("lineage")
        lineage = lineage if isinstance(lineage, Mapping) else {}
        folder = (_string(record.get("path")) or "").rstrip("/")
        outputs = tuple(f"{folder}/{name}" for name in self._file_names(record))
        revision = _revision(record)

        requested = _string(lineage.get("requested_input"))
        parent = _string(lineage.get("resolved_input_execution_id"))
        if parent is not None and parent not in self.records:
            parent = None
        referenced = self._referenced(record, step_id)
        if requested is not None:
            producer = parent or self.producer_of(requested)
            path = requested if producer is None else self._version_file(requested, producer)
            primary = Input(path, producer)
            # Other files it was given (a reference or a model) are inputs too.
            others = [item for item in referenced if item.path not in (path, requested)]
            return Step(step_id, record, (primary, *others), outputs, "recorded",
                        revision=revision)

        base = _string(lineage.get("base_head_execution_id"))
        subject = base if base in self.records and base != step_id else None
        if referenced:
            return Step(step_id, record, tuple(referenced), outputs, "named in arguments",
                        subject=subject, revision=revision)
        if subject is not None:
            return Step(step_id, record, (), outputs, "active version", subject=subject,
                        revision=revision)
        return Step(step_id, record, (), outputs, "none", revision=revision)

    def _version_file(self, requested: str, producer: str) -> str:
        """The file of ``producer`` a step read, even when the recorded path has since moved."""

        relative = self.relative(requested)
        if relative is not None and self.producer_of(relative) == producer:
            return relative
        return self.dataset_file(producer)

    def dataset_file(self, step_id: str) -> str:
        """The dataset a version step wrote (its lineage head path), else its first output."""

        nodes = self.lineage.get("nodes")
        node = nodes.get(step_id) if isinstance(nodes, Mapping) else None
        head = _string(node.get("head_path")) if isinstance(node, Mapping) else None
        if head is not None:
            return head
        # Read from the records, not self.steps: this runs while the steps are being built.
        record = self.records.get(step_id, {})
        folder = (_string(record.get("path")) or "").rstrip("/")
        names = self._file_names(record)
        if names:
            return f"{folder}/{names[0]}"
        return str(record.get("tool_name") or step_id)

    def find(self, target: str) -> str:
        """The step a target names: an execution ID (or its first 8+ characters), or a file."""

        text = target.strip()
        if text in self.steps:
            return text
        if re.fullmatch(r"[0-9a-f-]{8,}", text):
            matches = [step_id for step_id in self.steps if step_id.startswith(text)]
            if len(matches) == 1:
                return matches[0]
            if len(matches) > 1:
                raise LineageTargetError(
                    f"{target!r} matches {len(matches)} steps; give more of the ID"
                )
        producer = self.producer_of(text)
        if producer is not None:
            return producer
        # A copied output view whose links no longer resolve still ends in the short step ID.
        name = Path(text).name
        for short in reversed(SHORT_ID.findall(name)):
            matches = [step_id for step_id in self.steps if step_id.startswith(short)]
            if len(matches) == 1:
                return matches[0]
        raise LineageTargetError(
            f"{target!r} is not a step or file of the analysis in {self.session_dir}. Give an "
            "execution ID, a file under artifacts/, or one of the analysis's figures/, data/, "
            "tables/, reports/ or code/ files."
        )

    def default_target(self) -> str:
        head = active_head(self.lineage)
        if head is None or head not in self.steps:
            raise LineageTargetError(
                "this analysis has no dataset version yet; name an output or a step to trace"
            )
        return head

    # --- tracing -----------------------------------------------------------------------------

    def upstream(self, step_ids: Iterable[str]) -> list[str]:
        """Every step the given steps depend on, each after the steps it read from."""

        seen: set[str] = set()
        todo = list(step_ids)
        while todo:
            step_id = todo.pop()
            if step_id in seen or step_id not in self.steps:
                continue
            seen.add(step_id)
            todo += self.steps[step_id].parents
        return self._ordered(seen)

    def _ordered(self, chosen: set[str]) -> list[str]:
        ordered: list[str] = []
        placed: set[str] = set()

        def key(step_id: str) -> tuple[int, str]:
            return self.steps[step_id].revision, step_id

        def place(step_id: str, visiting: set[str]) -> None:
            if step_id in placed or step_id in visiting:
                return  # a hand-edited cycle must not hang or recurse forever
            visiting.add(step_id)
            for parent in sorted(
                (p for p in self.steps[step_id].parents if p in chosen), key=key
            ):
                place(parent, visiting)
            visiting.discard(step_id)
            placed.add(step_id)
            ordered.append(step_id)

        for step_id in sorted(chosen, key=key):
            place(step_id, set())
        return ordered

    def _result(self, record: Mapping[str, Any]) -> Mapping[str, Any]:
        """A step's committed result.json, read once; empty when absent or unreadable."""

        folder = _string(record.get("path"))
        if folder is None:
            return {}
        if folder not in self._results:
            try:
                value = json.loads((self.session_dir / folder / "result.json").read_text("utf-8"))
            except (OSError, ValueError):
                value = {}
            self._results[folder] = value if isinstance(value, Mapping) else {}
        return self._results[folder]

    def _recorded_evidence(self, step: Step) -> bool:
        """Whether a step recorded facts or decisions in its committed result."""

        result = self._result(step.record)
        return any(result.get(key) for key in ("facts_patch", "decisions_patch"))

    def evidence_for(self, order: list[str]) -> dict[str, list[str]]:
        """Read-only steps that recorded evidence or a decision about a version on the path."""

        on_path = set(order)
        found: dict[str, list[str]] = {}
        for step in sorted(self.steps.values(), key=lambda item: (item.revision, item.id)):
            if step.id in on_path or step.id in self.versions:
                continue
            about = step.inputs[0].step if step.link == "recorded" else step.subject
            if about is None or about not in on_path:
                continue
            if self.versions and about not in self.versions:
                continue
            if self._recorded_evidence(step):
                found.setdefault(about, []).append(step.id)
        return found

    def trace(self, targets: list[str]) -> Trace:
        if targets:
            names = [Path(target).name or target for target in targets]
            resolved = [self.find(target) for target in targets]
        else:
            head = self.default_target()
            version = self.dataset_file(head)
            names, resolved = [f"the active dataset version ({Path(version).name})"], [head]
        order = self.upstream(resolved)
        return Trace(
            labels=names, resolved=resolved, order=order, evidence=self.evidence_for(order)
        )

    # --- rendering ---------------------------------------------------------------------------

    def _short(self, path: str, step_id: str | None) -> str:
        if step_id is None:
            return path
        return f"{Path(path).name}@{step_id[:8]}"

    def _result_details(self, record: Mapping[str, Any]) -> Mapping[str, Any]:
        details = self._result(record).get("details")
        return details if isinstance(details, Mapping) else {}

    def parameters(self, step: Step) -> str:
        """Settings (defaults included) and counts recorded; IDs and long values omitted."""

        asked = step.record.get("arguments")
        asked = asked if isinstance(asked, Mapping) else {}
        inputs = {item.path for item in step.inputs}
        shown: list[str] = []
        for key, value in {**asked, **self._result_details(step.record)}.items():
            if str(key).endswith("_id"):
                continue
            if isinstance(value, str) and (value in inputs or self.relative(value) in inputs):
                continue
            rendered = json.dumps(value, default=str)
            if len(rendered) <= MAX_PARAM_CHARS:
                shown.append(f"{key}={rendered}")
        return ", ".join(shown)

    def _outputs(self, step: Step) -> str:
        names = [Path(path).name for path in step.outputs]
        if len(names) > MAX_OUTPUT_NAMES:
            more = len(names) - MAX_OUTPUT_NAMES
            return ", ".join(names[:MAX_OUTPUT_NAMES]) + f", +{more} more"
        return ", ".join(names) or "none"

    def _inputs(self, step: Step) -> str:
        if step.inputs:
            named = [self._short(item.path, item.step) for item in step.inputs if not item.inferred]
            inferred = [self._short(item.path, item.step) for item in step.inputs if item.inferred]
            parts = named + ([f"{', '.join(inferred)} (read by its code)"] if inferred else [])
            return ", ".join(parts)
        if step.subject is not None:
            path = self.dataset_file(step.subject)
            return f"{self._short(path, step.subject)} (the active version when it ran)"
        return "none recorded"

    def _environment(self, record: Mapping[str, Any]) -> Mapping[str, Any]:
        env = record.get("environment")
        return env if isinstance(env, Mapping) else {}

    def render(self, trace: Trace, *, settings: bool = True, skip: int = 0) -> str:
        head = active_head(self.lineage)
        title = ", ".join(trace.labels)
        lines = [f"# How {title} was made", "", f"Analysis: {self.session_dir}"]
        on_path = set(trace.order)
        sources = [
            item.path
            for step_id in trace.order
            if not any(parent in on_path for parent in self.steps[step_id].parents)
            for item in self.steps[step_id].inputs
            if item.step is None
        ]
        if sources:
            lines.append(f"Source data: {', '.join(dict.fromkeys(sources))}")
        lines += self._position(trace, head)
        lines += [
            "- Steps run oldest first; `file@id` is a file written by step `id`.",
            "- params: settings used (defaults included) and counts recorded; long values and IDs "
            "omitted." if settings else "- Settings omitted to fit; trace fewer outputs for them.",
            "- Full record of step `id`: artifacts/capabilities/*--<id>*/result.json.",
            "",
        ]
        if skip:
            lines += [
                f"[Steps 1-{skip} left out to fit; trace an input of step {skip + 1} for them.]",
                "",
            ]
        environments: dict[tuple[str, str], Mapping[str, Any]] = {}
        for number, step_id in enumerate(trace.order, 1):
            if number <= skip:
                continue
            step = self.steps[step_id]
            record = step.record
            env = self._environment(record)
            env_name = str(env.get("name") or "unknown")
            environments.setdefault(
                (env_name, str(env.get("runtime_fingerprint") or env.get("fingerprint") or "")), env
            )
            lines += [
                f"{number}. {step.tool} [{step_id[:8]}]",
                f"   skill: {record.get('skill_id', '?')} {record.get('skill_version', '?')}; "
                f"env: {env_name}",
                f"   in: {self._inputs(step)}",
                f"   out: {self._outputs(step)}",
                f"   did: {_one_line(record.get('summary'))}",
            ]
            if settings:
                params = self.parameters(step)
                if params:
                    lines.append(f"   params: {params}")
            scripts = [
                path for path in step.outputs if Path(path).suffix.lower() in SCRIPT_SUFFIXES
            ]
            if scripts:
                lines.append(f"   code: {', '.join(scripts)}")
            for evidence_id in trace.evidence.get(step_id, []):
                evidence = self.steps[evidence_id]
                summary = _one_line(evidence.record.get("summary"))
                if len(summary) > MAX_EVIDENCE_CHARS:
                    summary = summary[: MAX_EVIDENCE_CHARS - 1] + "…"
                lines.append(f"   checked: {evidence.tool} [{evidence_id[:8]}] {summary}")
            lines.append("")
        lines.append("Environments:")
        named = [name for name, _ in environments]
        for (env_name, fingerprint), env in environments.items():
            label = env_name
            if named.count(env_name) > 1 and fingerprint:
                label += f" ({fingerprint.removeprefix('sha256:')[:12]})"
            modules = env.get("module_versions")
            versions = ", ".join(
                f"{module} {version}"
                for module, version in (modules.items() if isinstance(modules, Mapping) else [])
            )
            lines.append(f"- {label}: {versions or 'versions not recorded'}")
        return "\n".join(lines) + "\n"

    def _position(self, trace: Trace, head: str | None) -> list[str]:
        """Whether each traced output belongs to the dataset version the analysis is on now."""

        if head is None or head not in self.steps:
            return [""]
        on_line = set(ancestry(self.lineage, head))
        places: dict[str, str] = {}
        for label, step_id in zip(trace.labels, trace.resolved, strict=True):
            versions = [item for item in self.upstream([step_id]) if item in self.versions]
            if not versions:
                continue
            latest = versions[-1]
            if latest == head:
                places[label] = "the active dataset version"
            elif latest in on_line:
                places[label] = "an earlier version of the active line"
            else:
                places[label] = (
                    "a version not on the active line (an alternative or abandoned branch)"
                )
        if not places:
            return [""]
        current = f"the active version is {self.steps[head].tool} [{head[:8]}]"
        kinds = set(places.values())
        if len(kinds) == 1 and len(places) == len(trace.labels):
            (place,) = kinds
            if place == "the active dataset version":
                active = f"{self.steps[head].tool} [{head[:8]}]"
                return [f"Built on the active dataset version, {active}.", ""]
            return [f"Built on {place}; {current}.", ""]
        lines = [f"Where each output was built ({current}):"]
        lines += [f"- {label}: {place}" for label, place in places.items()]
        return [*lines, ""]


def render_lineage(
    targets: list[str],
    session: Path | None = None,
    *,
    state: Mapping[str, Any] | None = None,
    max_bytes: int | None = None,
) -> str:
    """Text trace of how ``targets`` were made (the active version when none are given).

    Without ``state`` the checkpoint is read from disk without opening the session. With
    ``max_bytes`` (UTF-8) the per-step settings are dropped, and then the oldest steps elided, to
    fit.
    """

    if session is None:
        if not targets:
            raise SessionNotFoundError("name an output to trace, or give the analysis folder")
        session = find_session(targets[0])
    session = session.expanduser().resolve()
    if state is None:
        state = read_state_without_opening(session)
        if not state:
            raise SessionNotFoundError(f"no readable state.json in {session}")
    analysis = AnalysisLineage(state, session)
    trace = analysis.trace(list(targets))
    text = analysis.render(trace)

    def fits(value: str) -> bool:
        return max_bytes is None or len(value.encode("utf-8")) <= max_bytes

    if fits(text):
        return text
    for skip in range(len(trace.order)):
        text = analysis.render(trace, settings=False, skip=skip)
        if fits(text):
            return text
    return text.encode("utf-8")[: max_bytes or 0].decode("utf-8", errors="ignore")


def find_session(target: str) -> Path:
    path = Path(target).expanduser().absolute()
    for folder in [path, *path.parents]:
        if (folder / "state.json").is_file():
            return folder
    raise SessionNotFoundError(f"no analysis folder above {target}; pass --session")
