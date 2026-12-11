#!/usr/bin/env python3
"""Show how session outputs were made: a file --[step]--> file graph, then each step's record.

Usage: python3 scripts/scagent_lineage.py TARGET [TARGET ...] [--session DIR]
TARGET is a file under artifacts/capabilities/, a figures/ or code/ file whose name ends in a
short execution ID, or an execution ID.
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import NamedTuple

ARTIFACT_PATH = re.compile(r"artifacts/capabilities/[^\s\"')]+")
SHORT_ID = re.compile(r"\b[0-9a-f]{8}\b")


class Step(NamedTuple):
    id: str
    record: dict  # the step's entry in state.json "artifacts"
    inputs: list
    outputs: list
    link: str  # how the inputs are known


def session_relative(path):
    """Recorded paths may point at the session's original location; keep the artifacts/ tail."""
    match = ARTIFACT_PATH.search(str(path))
    return match.group(0).rstrip("/") if match else str(path)


def read_step(step_id, record):
    arguments = record["arguments"]
    requested = (record.get("lineage") or {}).get("requested_input")
    outputs = [f"{record['path']}/{file['relative_path']}" for file in record["files"]]
    if requested:
        return Step(step_id, record, [session_relative(requested)], outputs, "recorded")
    if "code" in arguments:
        # Custom code records no input, so take the artifact paths it reads.
        read = dict.fromkeys(ARTIFACT_PATH.findall(arguments["code"]))
        inputs = [path for path in read if path not in outputs]
        return Step(step_id, record, inputs, outputs, "inferred from code")
    if "path" in arguments:
        return Step(step_id, record, [arguments["path"]], outputs, "external")
    return Step(step_id, record, [], outputs, "none")


def find_step(target, steps, producer):
    path = session_relative(target)
    for output, step_id in producer.items():
        if path == output or path.startswith(output + "/"):
            return step_id
    # figures/ and code/ copies carry the short execution ID at the end of their name.
    for short in reversed(SHORT_ID.findall(target)):
        matches = [step_id for step_id in steps if step_id.startswith(short)]
        if len(matches) == 1:
            return matches[0]
    sys.exit(f"cannot map {target!r} to a step; pass a file under artifacts/capabilities/")


def upstream(step_ids, steps, producer):
    """Every step the targets depend on, oldest first."""
    seen, todo = set(), list(step_ids)
    while todo:
        step = steps[todo.pop()]
        if step.id not in seen:
            seen.add(step.id)
            todo += [producer[path] for path in step.inputs if path in producer]
    return sorted(seen, key=lambda step_id: steps[step_id].record["input_state_revision"])


def parameters(record, session):
    """Settings (defaults included) and counts the step recorded; IDs and long values omitted."""
    result = session / record["path"] / "result.json"
    used = json.loads(result.read_text())["details"] if result.is_file() else {}
    asked = {k: v for k, v in record["arguments"].items() if k not in ("code", "path")}
    used = {**asked, **used}
    return ", ".join(
        f"{key}={json.dumps(value)}"
        for key, value in used.items()
        if not key.endswith("_id") and len(json.dumps(value)) <= 80
    )


def describe(number, step, session, name):
    record = step.record
    source = "" if step.link == "recorded" else f" ({step.link})"
    lines = [
        f"{number}. {record['tool_name']} [{step.id[:8]}]",
        f"   skill: {record['skill_id']} {record['skill_version']}; "
        f"env: {record['environment']['name']}",
        f"   in: {', '.join(map(name, step.inputs)) or 'none'}{source}",
        f"   out: {', '.join(Path(path).name for path in step.outputs)}",
        f"   did: {record['summary']}",
    ]
    params = parameters(record, session)
    if params:
        lines.append(f"   params: {params}")
    if "code" in record["arguments"]:
        lines.append(f"   code: {record['path']}/analysis.py")
    return "\n".join(lines)


def find_session(target):
    path = Path(target).resolve()
    for folder in [path, *path.parents]:
        if (folder / "state.json").is_file():
            return folder
    sys.exit(f"no state.json above {target}; pass --session")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("targets", nargs="+")
    parser.add_argument("--session", type=Path)
    args = parser.parse_args()
    session = (args.session or find_session(args.targets[0])).resolve()
    state = json.loads((session / "state.json").read_text())

    steps = {step_id: read_step(step_id, rec) for step_id, rec in state["artifacts"].items()}
    producer = {path: step.id for step in steps.values() for path in step.outputs}
    targets = {target: find_step(target, steps, producer) for target in args.targets}
    order = upstream(targets.values(), steps, producer)

    def name(path):  # file@step keeps repeated names like analysis.py apart
        return f"{Path(path).name}@{producer[path][:8]}" if path in producer else path

    print(f"# Lineage of {', '.join(Path(target).name for target in targets)}\n")
    print(f"Session: {session}")
    print("- Steps run oldest first. `file@id` is a file written by step `id`.")
    print("- params: settings used (defaults included) and counts recorded; long values omitted.")
    print("- More on step `id`: artifacts/capabilities/*--<id>*/result.json for the full record,")
    print("  `grep <id> events.jsonl` for when it ran. Package versions are listed at the end.\n")
    for number, step_id in enumerate(order, 1):
        print(describe(number, steps[step_id], session, name) + "\n")
    print("Environments:")
    environments = {
        steps[step_id].record["environment"]["name"]: steps[step_id].record["environment"]
        for step_id in order
    }
    for env_name, env in environments.items():
        versions = ", ".join(f"{k} {v}" for k, v in env.get("module_versions", {}).items())
        print(f"- {env_name}: {versions or 'versions not recorded'}")


if __name__ == "__main__":
    main()
