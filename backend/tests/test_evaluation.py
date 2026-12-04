"""Software tests using labeled synthetic data; never real-model accuracy."""

import json

import polars as pl
import pytest

from ledgerlens.evaluation.cases import build_cases
from ledgerlens.evaluation.experiment import baseline, score_prediction


@pytest.fixture
def parquet(tmp_path, tools):
    from sqlalchemy import text

    with tools.engine.connect() as c:
        rows = [dict(r) for r in c.execute(text("SELECT * FROM complaints")).mappings()]
    p = tmp_path / "fixture.parquet"
    pl.DataFrame(rows).with_columns(
        pl.col("date_received").str.to_date()
    ).write_parquet(p)
    return p


def test_case_manifest_frozen_partition_and_strict_json(parquet):
    first = build_cases(parquet)
    second = build_cases(parquet)
    assert first["sha256"] == second["sha256"]
    assert len(first["cases"]) == 60
    assert sum(c["split"] == "held_out" for c in first["cases"]) == 40
    json.dumps(first, allow_nan=False)
    assert all(
        c["review"]["human_evidence_support"] == "unreviewed" for c in first["cases"]
    )


def test_workflow_does_not_read_expected_numeric_labels(tools, parquet):
    case = build_cases(parquet)["cases"][0]
    tools.fixture = None
    prediction = baseline(tools, case)
    case["expected"] = {"count": 999999}
    case["expected_status"] = "unsupported"
    unchanged = baseline(tools, case)
    assert unchanged["final"] == prediction["final"]
    scored = score_prediction(prediction, case, parquet)
    assert not scored["automatic_checks_pass"]
    assert scored["full_task_success"] is None


def test_failure_fixture_never_fabricates_a_count(parquet):

    # Scoring a failed protocol cannot turn into a successful answer.
    record = {
        "status": "failed",
        "error": {"message": "SYNTHETIC test failure"},
        "final": None,
        "events": [],
        "evidence": {},
    }
    case = {
        "kind": "tool_failure",
        "workflow_input": None,
        "fixture": "synthetic_tool_failure",
        "expected_status": "unsupported",
    }
    result = score_prediction(record, case, parquet)
    assert (
        not result["automatic_checks_pass"]
        and result["failure_category"] == "execution_error"
    )


def test_partial_and_repeated_sampling_metrics_are_distinct():
    from ledgerlens.evaluation.metrics import summarize

    cases = {"TEST_ONLY": {"expected_status": "completed"}}

    def prediction(repeat, passed):
        return {
            "case_id": "TEST_ONLY",
            "repeat": repeat,
            "scoring": {
                "automatic_checks_pass": passed,
                "checks": {
                    "label_count": passed,
                    "tool_results_match_duckdb": True,
                    "intended_scope_used": True,
                    "evidence_references_resolve": True,
                },
                "failure_category": None if passed else "TEST_ONLY",
            },
            "record": {
                "events": [],
                "final": {"claims": [{}]},
                "invalid_calls_or_outputs": 0,
                "elapsed_ms": 1,
                "token_usage": 1,
            },
        }

    assert summarize([prediction(0, True)], cases, repeats=3) is None
    result = summarize([prediction(i, i == 0) for i in range(3)], cases, repeats=3)
    assert result["automatic_pass_at_3"] == {"passed": 1, "total": 1}
    assert result["automatic_pass_power_3"] == {"passed": 0, "total": 1}
    assert result["full_task_success"] is None
    assert summarize([prediction(0, True)], cases)["automatic_pass_at_3"] is None


def test_ci_fixture_cannot_overwrite_research_snapshot(tmp_path):
    import os
    import subprocess
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    out = tmp_path / "processed"
    out.mkdir()
    (out / "manifest.json").write_text(
        json.dumps({"snapshot_id": "PROTECTED_RESEARCH_SNAPSHOT"})
    )
    (out / "complaints.parquet").write_bytes(b"PROTECTED_SENTINEL")
    result = subprocess.run(
        [sys.executable, str(root / "scripts/prepare_ci_snapshot.py")],
        cwd=root,
        env={**os.environ, "LEDGERLENS_DATA_DIR": str(tmp_path)},
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0 and "Refusing to overwrite" in result.stderr
    assert (out / "complaints.parquet").read_bytes() == b"PROTECTED_SENTINEL"


def test_manual_review_never_implies_approval_from_a_template(tmp_path):
    from ledgerlens.evaluation.reviews import ManualReview, load_reviews, review_summary

    entry = ManualReview(case_id="TEST_ONLY", model="qwen3:4b", run_id="SYNTHETIC_RUN")
    path = tmp_path / "reviews.json"
    path.write_text(
        json.dumps({"corpus_sha256": "TEST_ONLY", "reviews": [entry.model_dump()]})
    )
    assert load_reviews(path, "TEST_ONLY") == {}
    with pytest.raises(ValueError, match="another case manifest"):
        load_reviews(path, "OTHER_TEST_ONLY")
    prediction = {
        "case_id": "TEST_ONLY",
        "model": "qwen3:4b",
        "record": {"id": "ACTUAL_OTHER_TEST_RUN"},
    }
    # A clearly synthetic annotation cannot attach to another run or score a partial set.
    reviews = {
        ("qwen3:4b", "TEST_ONLY", "SYNTHETIC_RUN"): {
            "full_task_success": True,
            "evidence_support": "supported",
        }
    }
    assert review_summary([prediction], reviews)["full_task_success"] is None
    assert review_summary([prediction], reviews)["human_reviewed"] == 0
