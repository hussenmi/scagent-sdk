from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pytest

from scagent.cli import main
from scagent.state.trace import AnalysisLineage, LineageTargetError, render_lineage

COUNTS = "aaaaaaaa-0000-0000-0000-000000000001"
NORMALIZE = "bbbbbbbb-0000-0000-0000-000000000002"
PLOT = "cccccccc-0000-0000-0000-000000000003"
UNRELATED = "dddddddd-0000-0000-0000-000000000004"


def _step(step_id: str, tool: str, revision: int, files: list[str], **extra: Any) -> dict[str, Any]:
    return {
        "tool_name": tool,
        "skill_id": "skill",
        "skill_version": "1.0",
        "summary": f"{tool} ran",
        "path": f"artifacts/capabilities/{tool}--{step_id}",
        "files": [{"relative_path": name} for name in files],
        "input_state_revision": revision,
        "environment": {"name": "cpu", "module_versions": {"scanpy": "1.12"}},
        **extra,
    }


def _session(root: Path) -> Path:
    counts = f"artifacts/capabilities/count--{COUNTS}/counts.zarr"
    normalized = f"artifacts/capabilities/normalize--{NORMALIZE}/normalized.zarr"
    artifacts = {
        COUNTS: _step(COUNTS, "count", 1, ["counts.zarr"], arguments={"path": "/data/raw.h5ad"}),
        NORMALIZE: _step(
            NORMALIZE,
            "normalize",
            2,
            ["normalized.zarr"],
            arguments={},
            # Recorded at the session's original location, as in a copied session.
            lineage={"requested_input": f"/old/place/{counts}"},
        ),
        PLOT: _step(
            PLOT,
            "plot",
            4,
            ["analysis.py", "plot.png"],
            arguments={"code": f'ad.read_zarr(session_dir / "{normalized}")'},
        ),
        UNRELATED: _step(UNRELATED, "unrelated", 3, ["other.csv"], arguments={}),
    }
    (root / "state.json").write_text(json.dumps({"artifacts": artifacts}))
    details = {"target_sum": 10000, "matrix_id": "sha256:x", "sizes": list(range(100))}
    result = root / f"artifacts/capabilities/normalize--{NORMALIZE}/result.json"
    result.parent.mkdir(parents=True)
    result.write_text(json.dumps({"details": details}))
    return root


def test_lineage_walks_recorded_inferred_and_external_links(tmp_path: Path, capsys) -> None:
    session = _session(tmp_path)
    target = session / f"artifacts/capabilities/plot--{PLOT}/plot.png"

    assert main(["session", "lineage", str(target)]) == 0
    out = capsys.readouterr().out

    steps = [line for line in out.splitlines() if line[:1].isdigit()]
    assert steps == ["1. count [aaaaaaaa]", "2. normalize [bbbbbbbb]", "3. plot [cccccccc]"]
    assert "Source data: /data/raw.h5ad" in out
    assert "   in: /data/raw.h5ad\n" in out
    assert "   in: counts.zarr@aaaaaaaa\n" in out
    assert "   in: normalized.zarr@bbbbbbbb (read by its code)" in out
    assert "   params: target_sum=10000\n" in out
    assert f"   code: artifacts/capabilities/plot--{PLOT}/analysis.py" in out
    assert "- cpu: scanpy 1.12" in out


def test_lineage_resolves_outputs_view_names_and_rejects_unknown(tmp_path: Path, capsys) -> None:
    session = _session(tmp_path)
    figure = "figures/plot-png--plot--cccccccc.png"

    assert main(["session", "lineage", figure, "--session", str(session)]) == 0
    assert "3. plot [cccccccc]" in capsys.readouterr().out

    assert main(["session", "lineage", "figures/nothing.png", "--session", str(session)]) == 2
    assert "is not a step or file" in capsys.readouterr().err


# --- an analysis with a lineage forest, as the executor records it -----------------------------

ROOT = "10000000-0000-0000-0000-000000000000"
QC = "20000000-0000-0000-0000-000000000000"
CLUSTER = "30000000-0000-0000-0000-000000000000"
ALT = "40000000-0000-0000-0000-000000000000"
REVIEW = "50000000-0000-0000-0000-000000000000"
READ = "60000000-0000-0000-0000-000000000000"
SIDE_REVIEW = "70000000-0000-0000-0000-000000000000"


def _recorded(
    step_id: str, tool: str, revision: int, files: list[str], parent: str | None, **extra: Any
) -> dict[str, Any]:
    folder = f"artifacts/capabilities/{tool}--{step_id}"
    lineage: dict[str, Any] = {"base_head_execution_id": parent}
    if parent is not None:
        lineage.update(
            requested_input=f"/somewhere/else/{tool}-input-that-moved.zarr",
            resolved_input_execution_id=parent,
        )
    return {
        **_step(step_id, tool, revision, files),
        "path": folder,
        "lineage": lineage,
        **extra,
    }


def _forest(root: Path, *, active: str = CLUSTER) -> Path:
    """Counts -> QC -> clustering, a sibling clustering branched from QC, and read-only steps."""

    artifacts = {
        ROOT: {
            **_step(ROOT, "materialize", 1, ["counts.zarr"]),
            "lineage": {"requested_input": "/data/raw.h5ad"},
            "arguments": {"path": "/data/raw.h5ad"},
        },
        QC: _recorded(QC, "qc", 2, ["qc.zarr", "qc.png"], ROOT),
        CLUSTER: _recorded(
            CLUSTER, "cluster", 3, ["clustered.zarr"], QC, arguments={"resolution": 1.0}
        ),
        ALT: _recorded(ALT, "cluster", 5, ["clustered.zarr"], QC, arguments={"resolution": 2.0}),
        # A review that records a decision about the clustering but reads no file.
        REVIEW: {
            **_step(REVIEW, "review", 4, []),
            "lineage": {"base_head_execution_id": CLUSTER},
            "summary": "Recorded decision 'keep'.\n\nAll clusters retained.",
        },
        # Read-only inspection with no recorded evidence: not part of the story.
        READ: {
            **_step(READ, "read_file", 4, []),
            "lineage": {"base_head_execution_id": CLUSTER},
        },
        SIDE_REVIEW: {
            **_step(SIDE_REVIEW, "review", 6, []),
            "lineage": {"base_head_execution_id": ALT},
        },
    }
    nodes = {
        ROOT: {"parent_execution_id": None},
        QC: {"parent_execution_id": ROOT},
        CLUSTER: {"parent_execution_id": QC},
        ALT: {"parent_execution_id": QC, "branch_intent": True},
    }
    for record in artifacts.values():
        folder = root / record["path"]
        folder.mkdir(parents=True, exist_ok=True)
        for item in record["files"]:
            (folder / item["relative_path"]).write_text("x")
    for step_id in (REVIEW, SIDE_REVIEW):
        (root / artifacts[step_id]["path"] / "result.json").write_text(
            json.dumps({"facts_patch": {"review": {"decision": "keep"}}})
        )
    (root / "state.json").write_text(
        json.dumps(
            {
                "artifacts": artifacts,
                "lineage": {"active_execution_id": active, "nodes": nodes},
            }
        )
    )
    view = root / "data"
    view.mkdir()
    os.symlink(f"../{artifacts[CLUSTER]['path']}/clustered.zarr", view / "clustered.zarr")
    return root


def _step_lines(text: str) -> list[str]:
    return [line for line in text.splitlines() if line[:1].isdigit()]


def test_recorded_parent_ids_win_over_paths_that_no_longer_resolve(tmp_path: Path) -> None:
    session = _forest(tmp_path)

    text = render_lineage([CLUSTER], session)

    assert _step_lines(text) == [
        "1. materialize [10000000]",
        "2. qc [20000000]",
        "3. cluster [30000000]",
    ]
    assert "   in: qc.zarr@20000000\n" in text
    assert "Source data: /data/raw.h5ad" in text
    assert "Built on the active dataset version, cluster [30000000]." in text


def test_output_view_links_and_paths_inside_a_store_find_their_step(tmp_path: Path) -> None:
    session = _forest(tmp_path)
    analysis = AnalysisLineage(json.loads((session / "state.json").read_text()), session)

    # The view name carries no step ID, so only the link says where it points.
    assert analysis.find(str(session / "data" / "clustered.zarr")) == CLUSTER
    assert analysis.find("data/clustered.zarr") == CLUSTER
    assert analysis.find(f"artifacts/capabilities/qc--{QC}/qc.zarr/obs/leiden") == QC
    assert analysis.find("20000000") == QC


def test_a_view_name_whose_link_was_lost_is_found_through_the_index(tmp_path: Path) -> None:
    session = _forest(tmp_path)
    (session / "data" / "clustered.zarr").unlink()  # as in a copy that dropped the links
    canonical = f"artifacts/capabilities/cluster--{CLUSTER}/clustered.zarr"
    index = {
        "aliases": [{"view_path": "data/final.zarr", "canonical_path": canonical}],
        "categories": {"data": [{"view_path": "data/clustered.zarr", "canonical_path": canonical}]},
    }
    (session / "outputs.json").write_text(json.dumps(index))
    analysis = AnalysisLineage(json.loads((session / "state.json").read_text()), session)

    assert analysis.find("data/clustered.zarr") == CLUSTER
    assert analysis.find(str(session / "data" / "final.zarr")) == CLUSTER


def test_a_relative_path_from_the_working_directory_is_understood(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    session = _forest(tmp_path / "analysis")
    monkeypatch.chdir(tmp_path)

    analysis = AnalysisLineage(json.loads((session / "state.json").read_text()), session)

    assert analysis.find("analysis/data/clustered.zarr") == CLUSTER


def test_reviews_and_decisions_are_listed_under_the_version_they_examined(tmp_path: Path) -> None:
    session = _forest(tmp_path)

    text = render_lineage([CLUSTER], session)

    # One line, newlines in the summary collapsed.
    assert "   checked: review [50000000] Recorded decision 'keep'. All clusters retained." in text
    assert "read_file" not in text  # recorded no evidence
    assert "70000000" not in text  # examined the other branch


def test_a_read_only_step_is_traced_through_the_version_it_examined(tmp_path: Path) -> None:
    session = _forest(tmp_path)

    text = render_lineage([REVIEW], session)

    assert _step_lines(text)[-1] == "4. review [50000000]"
    assert "   in: clustered.zarr@30000000 (the active version when it ran)" in text


def test_the_trace_says_when_an_output_is_off_the_active_line(tmp_path: Path) -> None:
    session = _forest(tmp_path)

    branch = render_lineage([ALT], session)
    earlier = render_lineage([QC], session)

    assert "not on the active line" in branch
    assert _step_lines(branch)[-1] == "3. cluster [40000000]"
    assert "cluster [30000000]" not in "\n".join(_step_lines(branch))
    assert "   checked: review [70000000]" in branch
    assert "50000000" not in branch
    assert "Built on an earlier version of the active line" in earlier


def test_no_target_traces_the_active_version(tmp_path: Path, capsys) -> None:
    session = _forest(tmp_path, active=ALT)

    assert main(["session", "lineage", "--session", str(session)]) == 0
    out = capsys.readouterr().out

    assert out.startswith("# How the active dataset version (clustered.zarr) was made")
    assert _step_lines(out)[-1] == "3. cluster [40000000]"
    assert "params: resolution=2.0" in out


def test_no_target_without_a_dataset_version_is_a_clear_error(tmp_path: Path) -> None:
    state = {"artifacts": {UNRELATED: _step(UNRELATED, "inspect", 1, [])}}
    (tmp_path / "state.json").write_text(json.dumps(state))

    with pytest.raises(LineageTargetError, match="no dataset version yet"):
        render_lineage([], tmp_path)


def test_a_long_trace_is_shortened_to_fit(tmp_path: Path) -> None:
    session = _forest(tmp_path)
    full = render_lineage([CLUSTER], session)

    no_settings = render_lineage([CLUSTER], session, max_bytes=len(full) - 1)
    assert "params:" not in no_settings
    assert "Settings omitted to fit" in no_settings

    tight = render_lineage([CLUSTER], session, max_bytes=len(no_settings) - 1)
    assert len(tight) < len(no_settings)
    assert "left out to fit" in tight
    assert _step_lines(tight)[-1] == "3. cluster [30000000]"


def test_malformed_records_and_odd_arguments_never_break_a_trace(tmp_path: Path) -> None:
    looped_a = "a1000000-0000-0000-0000-000000000000"
    looped_b = "b1000000-0000-0000-0000-000000000000"
    artifacts: dict[str, Any] = {
        "not-a-record": "garbage",
        looped_a: {
            **_step(looped_a, "a", 1, ["a.zarr"]),
            "lineage": {"requested_input": "x", "resolved_input_execution_id": looped_b},
            # A long report and a list value used to be mistaken for paths or set members.
            "arguments": {"report": "word " * 2000, "groups": [1, 2], "nested": {"p": "/x"}},
        },
        looped_b: {
            **_step(looped_b, "b", 2, ["b.zarr"]),
            "lineage": {"requested_input": "y", "resolved_input_execution_id": looped_a},
            "files": "not a list",
        },
    }
    (tmp_path / "state.json").write_text(json.dumps({"artifacts": artifacts, "lineage": []}))

    text = render_lineage([looped_a], tmp_path)

    # A hand-edited cycle is walked once, without hanging.
    assert sorted(line[3:] for line in _step_lines(text)) == ["a [a1000000]", "b [b1000000]"]


def test_an_ambiguous_id_prefix_asks_for_more(tmp_path: Path) -> None:
    first, second = "abcd1234-0000-0000-0000-000000000001", "abcd1234-0000-0000-0000-000000000002"
    state = {"artifacts": {first: _step(first, "a", 1, []), second: _step(second, "b", 2, [])}}
    analysis = AnalysisLineage(state, tmp_path)

    with pytest.raises(LineageTargetError, match="matches 2 steps; give more of the ID"):
        analysis.find("abcd1234")
    assert analysis.find("abcd1234-0000-0000-0000-000000000002") == second


def test_a_path_given_as_an_argument_is_named_not_inferred(tmp_path: Path) -> None:
    session = _forest(tmp_path)
    figure = str(session / f"artifacts/capabilities/qc--{QC}/qc.png")
    reader = "e0000000-0000-0000-0000-000000000000"
    coder = "f0000000-0000-0000-0000-000000000000"
    state = json.loads((session / "state.json").read_text())
    state["artifacts"][reader] = {
        **_step(reader, "read_image", 7, []),
        "arguments": {"path": figure, "also": [f"artifacts/capabilities/qc--{QC}/qc.zarr"]},
    }
    state["artifacts"][coder] = {
        **_step(coder, "code", 8, []),
        "arguments": {"code": f'open("{figure}")'},
    }

    text = render_lineage([reader], session, state=state)
    code = render_lineage([coder], session, state=state)

    assert "   in: qc.png@20000000, qc.zarr@20000000\n" in text
    assert "   in: qc.png@20000000 (read by its code)" in code


def test_each_of_several_outputs_gets_its_own_place(tmp_path: Path) -> None:
    session = _forest(tmp_path)

    both = render_lineage([CLUSTER, ALT], session)
    same = render_lineage([CLUSTER, REVIEW], session)

    assert "Where each output was built (the active version is cluster [30000000]):" in both
    assert f"- {CLUSTER}: the active dataset version" in both
    assert f"- {ALT}: a version not on the active line" in both
    assert "Built on the active dataset version, cluster [30000000]." in same


def test_a_broken_link_pointing_outside_still_finds_its_step(tmp_path: Path) -> None:
    session = _forest(tmp_path / "copy")
    canonical = f"artifacts/capabilities/cluster--{CLUSTER}/clustered.zarr"
    # A hand-made absolute link to nowhere, and one into the analysis's original location.
    os.symlink(tmp_path / "gone" / "x.zarr", session / "data" / "indexed.zarr")
    os.symlink(tmp_path / "original" / canonical, session / "data" / "original.zarr")
    index = {"aliases": [{"view_path": "data/indexed.zarr", "canonical_path": canonical}]}
    (session / "outputs.json").write_text(json.dumps(index))
    analysis = AnalysisLineage(json.loads((session / "state.json").read_text()), session)

    assert analysis.find("data/indexed.zarr") == CLUSTER
    assert analysis.find("data/original.zarr") == CLUSTER


def test_the_size_limit_counts_utf8_bytes(tmp_path: Path) -> None:
    session = _forest(tmp_path)
    state = json.loads((session / "state.json").read_text())
    for record in state["artifacts"].values():
        record["summary"] = "µ→✓ " * 30
    full = render_lineage([CLUSTER], session, state=state)
    limit = len(full) - 1  # fits in characters, not in bytes

    text = render_lineage([CLUSTER], session, state=state, max_bytes=limit)

    assert len(full) <= limit + 1 < len(full.encode("utf-8"))
    assert len(text.encode("utf-8")) <= limit
