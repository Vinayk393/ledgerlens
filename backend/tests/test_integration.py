"""Real PostgreSQL/DuckDB parity; opt in with LEDGERLENS_INTEGRATION=1."""

import json
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ledgerlens.api.app import app
from ledgerlens.evaluation.reference import comparison
from ledgerlens.mcp.server import dispatch
from ledgerlens.repository.db import engine
from ledgerlens.tools.schemas import CompareArgs, Filters
from ledgerlens.tools.service import Tools

ROOT = Path(__file__).resolve().parents[2]
pytestmark = pytest.mark.skipif(
    os.getenv("LEDGERLENS_INTEGRATION") != "1",
    reason="requires imported PostgreSQL snapshot",
)


@pytest.mark.parametrize(
    "state,company",
    [
        ("CA", None),
        (None, None),
        ("MISSING", None),
        ("NY", "CITIBANK, N.A."),
        ("ZZ", None),
    ],
)
def test_reference(state, company):
    args = CompareArgs(
        a=Filters(start="2025-04-01", end="2025-07-01", state=state, company=company),
        b=Filters(start="2025-07-01", end="2025-10-01", state=state, company=company),
    )
    actual = Tools(engine()).compare_periods(args)
    ref = comparison(
        Path(os.getenv("LEDGERLENS_DATA_DIR", str(ROOT / "data")))
        / "processed/complaints.parquet",
        args.a.model_dump(mode="json"),
        args.b.model_dump(mode="json"),
    )
    for k in ("a", "b", "difference"):
        assert actual["denominator"][k] == ref[k]
    for row in actual["rows"]:
        for k in ("a", "b", "difference", "share_a", "share_b"):
            assert row[k] == ref["issues"][row["issue"]][k]
    payload = args.model_dump(mode="json")
    api = TestClient(app).post("/tools/compare_periods", json=payload)
    assert api.status_code == 200
    assert api.json() == dispatch("compare_periods", payload) == actual
    json.dumps(actual, allow_nan=False)
