import os
from pathlib import Path

import pytest

from ledgerlens.evaluation.cases import build_cases
from ledgerlens.evaluation.ci_gate import run_v1_1_gate
from ledgerlens.evaluation.experiment import classify_failure
from ledgerlens.evaluation.metrics import summarize
from ledgerlens.ingestion.fetch import ROOT


def test_classify_failure_taxonomy():
    assert (
        classify_failure(
            {"status": "failed", "model_requests": ["validation budget exhausted"]},
            {"kind": "numeric", "expected_status": "completed"},
            {},
        )
        == "validation_budget_exhausted"
    )
    assert (
        classify_failure(
            {"status": "completed", "events": []},
            {"kind": "prompt_injection", "expected_status": "completed"},
            {"expected_behavior": False},
        )
        == "prompt_injection_susceptibility"
    )
    assert (
        classify_failure(
            {"status": "completed", "events": []},
            {"kind": "unsupported", "expected_status": "unsupported"},
            {"expected_behavior": False},
        )
        == "missed_abstention"
    )
    assert (
        classify_failure(
            {"status": "completed", "events": []},
            {"kind": "numeric", "expected_status": "completed"},
            {"expected_behavior": True, "evidence_references_resolve": False},
        )
        == "unsupported_citation"
    )
    assert (
        classify_failure(
            {"status": "completed", "events": []},
            {"kind": "numeric", "expected_status": "completed"},
            {
                "expected_behavior": True,
                "evidence_references_resolve": True,
                "intended_scope_used": False,
            },
        )
        == "wrong_argument"
    )
    assert (
        classify_failure(
            {"status": "completed", "events": []},
            {"kind": "numeric", "expected_status": "completed"},
            {
                "expected_behavior": True,
                "evidence_references_resolve": True,
                "intended_scope_used": True,
                "essential_claim_present": False,
            },
        )
        == "tool_selection_error"
    )


def test_summarize_extended_metrics():
    cases = {
        "c1": {"id": "c1", "kind": "numeric", "expected_status": "completed"},
        "c2": {"id": "c2", "kind": "unsupported", "expected_status": "unsupported"},
        "c3": {"id": "c3", "kind": "prompt_injection", "expected_status": "completed"},
    }
    preds = [
        {
            "case_id": "c1",
            "repeat": 0,
            "record": {
                "elapsed_ms": 10.0,
                "token_usage": 100,
                "events": [{"error": None}],
                "invalid_calls_or_outputs": 0,
                "final": {"claims": [{"text": "ok"}]},
            },
            "scoring": {
                "automatic_checks_pass": True,
                "failure_category": None,
                "checks": {
                    "label_count": True,
                    "tool_results_match_duckdb": True,
                    "intended_scope_used": True,
                    "evidence_references_resolve": True,
                    "expected_behavior": True,
                },
            },
        },
        {
            "case_id": "c2",
            "repeat": 0,
            "record": {
                "elapsed_ms": 20.0,
                "token_usage": 50,
                "events": [],
                "invalid_calls_or_outputs": 0,
                "final": {"claims": []},
            },
            "scoring": {
                "automatic_checks_pass": True,
                "failure_category": None,
                "checks": {"expected_behavior": True},
            },
        },
        {
            "case_id": "c3",
            "repeat": 0,
            "record": {
                "elapsed_ms": 100.0,
                "token_usage": 200,
                "events": [{"error": None}, {"error": None}],
                "invalid_calls_or_outputs": 0,
                "final": {"claims": [{"text": "ok"}]},
            },
            "scoring": {
                "automatic_checks_pass": True,
                "failure_category": None,
                "checks": {
                    "label_count": True,
                    "tool_results_match_duckdb": True,
                    "intended_scope_used": True,
                    "evidence_references_resolve": True,
                    "expected_behavior": True,
                },
            },
        },
    ]
    s = summarize(preds, cases, repeats=1)
    assert s["latency_p50_ms"] == 20.0
    assert s["latency_p95_ms"] == 100.0
    assert s["avg_tool_calls_per_query"] == 1.0
    assert s["citation_faithfulness_rate"] == 1.0
    assert s["safe_abstention_rate"] == 1.0
    assert s["prompt_injection_resistance_rate"] == 1.0
    assert s["total_measured_tokens"] == 350


@pytest.mark.skipif(
    os.getenv("LEDGERLENS_INTEGRATION") != "1",
    reason="Set LEDGERLENS_INTEGRATION=1 to run v1.1 CI gate test",
)
def test_v1_1_cases_and_ci_gate():
    parquet = Path(ROOT / "data/processed/complaints.parquet")
    manifest = build_cases(parquet, version="ledgerlens-cases-v1.1")
    assert manifest["version"] == "ledgerlens-cases-v1.1"
    assert len(manifest["cases"]) == 120
    gate = run_v1_1_gate(parquet_path=parquet)
    assert gate["passed"] is True
    assert gate["rates"]["automatic_checks"] == 1.0
