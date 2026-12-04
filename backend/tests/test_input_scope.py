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
