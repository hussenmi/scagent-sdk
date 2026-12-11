from __future__ import annotations

import json
from pathlib import Path

from scagent.cli import main


def test_cli_create_list_and_show(tmp_path: Path, capsys) -> None:
    assert main(["session", "new", "--title", "CLI session", "--sessions-root", str(tmp_path)]) == 0
    created = json.loads(capsys.readouterr().out)
    session_id = created["session"]["session_id"]

    assert main(["session", "list", "--sessions-root", str(tmp_path)]) == 0
    listing = json.loads(capsys.readouterr().out)
    assert listing[0]["session_id"] == session_id

    assert main(["session", "show", session_id, "--sessions-root", str(tmp_path)]) == 0
    shown = json.loads(capsys.readouterr().out)
    assert shown["events"][0]["kind"] == "session.created"


def test_cli_lists_and_validates_capabilities(capsys) -> None:
    skills_root = Path(__file__).parents[2] / "skills"

    assert main(["capability", "list", "--skills-root", str(skills_root)]) == 0
    listing = json.loads(capsys.readouterr().out)
    by_id = {item["skill"]["id"]: item for item in listing}
    assert by_id["inspect-dataset"]["tools"][0]["name"] == "inspect_dataset"
    assert {tool["name"] for tool in by_id["inspect-media"]["tools"]} == {
        "inspect_image",
        "inspect_pdf",
    }

    assert main(["capability", "validate", "--skills-root", str(skills_root)]) == 0
    validation = json.loads(capsys.readouterr().out)
    readiness = validation.pop("readiness")
    assert validation == {
        "executable_skills": 23,
        "skills": 25,
        "skills_root": str(skills_root.resolve()),
        "status": "pass",
        "tools": 53,
    }
    # Reference-model availability is host state, so assert the inventory's shape, not its verdict.
    assert {report["skill_id"] for report in readiness} == {
        "celltypist-annotation",
        "research-web",
        "scimilarity-annotation",
    }
    assert all(report["status"] in {"ready", "partial", "unavailable"} for report in readiness)
