"""Public artifact contract and integrity, checked against the independent Parquet path."""

import hashlib
import json
import os
from pathlib import Path

import duckdb
import pytest

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "frontend/public/data"


@pytest.mark.skipif(not (OUT / "index.json").exists(), reason="run public export first")
def test_export_integrity():
    index = json.loads((OUT / "index.json").read_text())
    allowed = set(index["public_fields"])
    for state, meta in index["shards"].items():
        raw = (OUT / f"shards/{state}.json").read_bytes()
        assert (
            len(raw) == meta["bytes"]
            and hashlib.sha256(raw).hexdigest() == meta["sha256"]
        )
        data = json.loads(raw)
        assert data["snapshot_id"] == index["snapshot"]["snapshot_id"]
        assert sum(r[3] for r in data["rows"]) == data["population_count"]
        for r in data["rows"]:
            assert len(r) == 4 and all(isinstance(v, int) and v >= 0 for v in r)
            assert (
                r[0] < len(index["months"])
                and r[1] < len(index["companies"])
                and r[2] < len(index["issues"])
            )
        for r in data["examples"]:
            assert set(r) == allowed
            assert r["source_url"].endswith("/" + r["complaint_id"])
    national = json.loads((OUT / "shards/ALL.json").read_text())
    assert national["population_count"] == index["snapshot"]["row_count"]
    assert (
        sum(
            json.loads((OUT / f"shards/{s}.json").read_text())["population_count"]
            for s in index["states"]
            if s != "ALL"
        )
        == national["population_count"]
    )


@pytest.mark.skipif(
    os.getenv("LEDGERLENS_FIXTURE") == "1"
    or not (ROOT / "data/processed/complaints.parquet").exists(),
    reason="requires complete real local snapshot, not CI subset",
)
def test_all_export_cells_against_duckdb():
    index = json.loads((OUT / "index.json").read_text())
    con = duckdb.connect()
    cells = con.execute(
        "SELECT state,strftime(date_received,'%Y-%m'),company,issue,count(*) FROM read_parquet(?) GROUP BY ALL",
        [str(ROOT / "data/processed/complaints.parquet")],
    ).fetchall()
    lookup = {(s or "MISSING", m, c, i): n for s, m, c, i, n in cells}
    exported = 0
    for state in index["states"]:
        if state == "ALL":
            continue
        data = json.loads((OUT / f"shards/{state}.json").read_text())
        for m, c, i, n in data["rows"]:
            assert (
                lookup[
                    (
                        state,
                        index["months"][m],
                        index["companies"][c],
                        index["issues"][i],
                    )
                ]
                == n
            )
            exported += 1
    assert exported == len(lookup)


def test_deliberate_recording_and_evaluation_artifacts():
    index_path = OUT / "investigations.json"
    if not index_path.exists():
        pytest.skip("No prepared recordings")
    index = json.loads(index_path.read_text())
    assert index["publication_status"] == "unpublished"
    ids = {r["id"] for r in index["runs"]}
    assert {p.stem for p in (OUT / "investigations").glob("*.json")} == ids

    def no_private_fields(value):
        if isinstance(value, dict):
            assert not {"thinking", "response", "reasoning", "analysis"} & value.keys()
            for v in value.values():
                no_private_fields(v)
        elif isinstance(value, list):
            for v in value:
                no_private_fields(v)

    for p in (OUT / "investigations").glob("*.json"):
        no_private_fields(json.loads(p.read_text()))
    evaluation = OUT / "evaluations.json"
    if evaluation.exists():
        data = json.loads(evaluation.read_text())
        for m in data.get("models", []):
            if m.get("human_reviewed", 0) < m["expected"]:
                assert m["full_task_success"] is None
            if m["completed"] < m["expected"]:
                assert "automatic_checks_pass" not in m
        for case in data.get("cases", []):
            path = OUT.parent / case["artifact"].removeprefix("/")
            result = json.loads(path.read_text())
            no_private_fields(result)
            if result.get("human_review") is None:
                assert result["scoring"]["human_evidence_support"] == "unreviewed"
                assert result["scoring"]["full_task_success"] is None


@pytest.mark.skipif(
    os.getenv("LEDGERLENS_FIXTURE") == "1"
    or not (ROOT / "data/processed/complaints.parquet").exists(),
    reason="requires frozen real snapshot",
)
def test_every_exported_source_record_resolves_in_snapshot():
    index = json.loads((OUT / "index.json").read_text())
    examples = {}
    for state in index["states"]:
        for row in json.loads((OUT / f"shards/{state}.json").read_text())["examples"]:
            if row["complaint_id"] in examples:
                assert examples[row["complaint_id"]] == row
            examples[row["complaint_id"]] = row
    con = duckdb.connect()
    fields = [k for k in index["public_fields"] if k != "source_url"]
    expected = {
        r[0]: dict(zip(fields, r))
        for r in con.execute(
            "SELECT " + ",".join(fields) + " FROM read_parquet(?)",
            [str(ROOT / "data/processed/complaints.parquet")],
        ).fetchall()
    }
    for key, row in examples.items():
        assert key in expected
        actual = {k: row[k] for k in fields}
        original = expected[key]
        original["date_received"] = original["date_received"].isoformat()
        assert actual == original
    con.close()


def test_unvalidated_finish_prose_never_enters_public_trace():
    from ledgerlens.export.investigations import public_request

    request = {
        "phase": "plan",
        "selection": {
            "action": "finish",
            "arguments": {"reason": "SYNTHETIC_UNVALIDATED_INTERMEDIATE_PROSE"},
        },
        "response": "SYNTHETIC_PRIVATE_FIELD",
    }
    result = public_request(request)
    assert "SYNTHETIC_" not in json.dumps(result)
    assert result["selection"] == {"action": "finish", "arguments": {}}
    assert result["unvalidated_intermediate_prose_discarded"] is True
    actual = {
        "phase": "plan",
        "selection": {"action": "get_complaint", "arguments": {"complaint_id": "1"}},
    }
    assert public_request(actual) == actual
