"""Synthetic analytical edge-case fixture shared by protocol tests."""

from datetime import date

import pytest
from sqlalchemy import create_engine, insert
from sqlalchemy.pool import StaticPool

from ledgerlens.repository.models import Base, Complaint, Snapshot
from ledgerlens.tools.service import Tools


@pytest.fixture
def tools():
    e = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(e)
    with e.begin() as c:
        c.execute(insert(Snapshot), {"id": "TEST_ONLY", "metadata_json": {}})
        c.execute(
            insert(Complaint),
            [
                dict(
                    snapshot_id="TEST_ONLY",
                    complaint_id=str(i),
                    date_received=date(2025, m, 1),
                    product="Credit card",
                    issue=issue,
                    company="TEST_ONLY",
                    state=state,
                )
                for i, m, issue, state in [
                    (1, 4, "A", "CA"),
                    (2, 7, "A", "CA"),
                    (3, 8, "B", "CA"),
                    (4, 8, "B", None),
                ]
            ],
        )
    return Tools(e)
