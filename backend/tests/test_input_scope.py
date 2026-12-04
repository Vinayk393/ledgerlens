"""Entry validation checks; no model inference or accuracy measurement."""

import pytest
from fastapi.testclient import TestClient

from ledgerlens.agent.input_scope import validate_question_scope
from ledgerlens.api.app import app


@pytest.mark.parametrize(
    "question",
    [
        "How many CA mortgage complaints in Q2 2025?",
        "Compare student loan complaints and credit-card complaints in CA Q2 and Q3 2025.",
        "Count CA credit-card complaints received in January 2026.",
        "How many CA credit-card complaints were received in May 2025?",
        "Count CA credit-card complaints in 2025.",
    ],
)
def test_unsupported_scope_rejected_before_inference(question):
    assert (
        TestClient(app).post("/investigate", json={"question": question}).status_code
        == 422
    )


def test_original_company_and_snapshot_boundary_not_silently_changed():
    q = "Count credit-card complaints in CA for CITIBANK, N.A. from 2024-01-01 to 2026-01-01 exclusive."
    assert validate_question_scope(q) == q
    q = "Count CA credit-card complaints about a mortgage payment in Q2 2025."
    assert validate_question_scope(q) == q


def test_database_failure_is_structured_and_does_not_leak_driver_details(monkeypatch):
    from sqlalchemy.exc import SQLAlchemyError

    def unavailable(*args, **kwargs):
        raise SQLAlchemyError("SYNTHETIC_DRIVER_DETAIL_MUST_NOT_LEAK")

    monkeypatch.setattr("ledgerlens.api.app.Tools", unavailable)
    response = TestClient(app).post("/tools/get_complaint", json={"complaint_id": "1"})
    assert response.status_code == 503
    assert response.json()["error"]["type"] == "database_unavailable"
    assert "SYNTHETIC_DRIVER_DETAIL" not in response.text


@pytest.mark.parametrize(
    "question,state",
    [
        ("Count Alaska credit-card complaints in Q1 2025", "AK"),
        ("How many OH complaints in Q4 2024?", "OH"),
        ("Count West Virginia complaints in Q2 2025", "WV"),
        ("Count nationwide complaints in Q3 2025", None),
        ("Count missing geography in the whole snapshot", "MISSING"),
    ],
)
def test_selected_scope_rejects_substituted_geography(question, state):
    from ledgerlens.agent.input_scope import validate_selected_scope

    validate_selected_scope(question, "aggregate_complaints", {"state": state})
    wrong = "CA" if state != "CA" else None
    with pytest.raises(ValueError):
        validate_selected_scope(question, "aggregate_complaints", {"state": wrong})
