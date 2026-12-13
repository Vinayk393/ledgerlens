import os

import pytest
from sqlalchemy import text

from ledgerlens.repository.benchmark import render_markdown
from ledgerlens.repository.db import engine


@pytest.mark.skipif(
    os.getenv("LEDGERLENS_INTEGRATION") != "1",
    reason="Set LEDGERLENS_INTEGRATION=1 to run PostgreSQL index checks",
)
def test_migration_0002_indexes_present():
    expected = {
        "ix_complaints_snap_state_date",
        "ix_complaints_snap_company_date",
        "ix_complaints_snap_issue_date",
        "ix_complaints_snap_date_id",
        "ix_complaints_company_trgm",
        "ix_complaints_issue_trgm",
    }
    with engine().connect() as conn:
        found = {
            r[0]
            for r in conn.execute(
                text(
                    "SELECT indexname FROM pg_indexes WHERE tablename = 'complaints'"
                )
            ).fetchall()
        }
    assert expected.issubset(found)


def test_benchmark_markdown_render():
    sample = {
        "snapshot_id": "snap-1",
        "row_count": 100,
        "explain_before": {
            "q1": {"execution_time_ms": 10.0, "node_types": ["Seq Scan"]}
        },
        "explain_after": {
            "q1": {"execution_time_ms": 1.0, "node_types": ["Index Only Scan"]}
        },
        "pg_vs_duckdb": {
            "agg1": {
                "postgres_median_ms": 20.0,
                "duckdb_median_ms": 2.0,
                "duckdb_speedup_x": 10.0,
            }
        },
    }
    md = render_markdown(sample)
    assert "10.0x" in md
    assert "Index Only Scan" in md
