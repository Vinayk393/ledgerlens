"""PostgreSQL EXPLAIN (ANALYZE, BUFFERS) and PG vs DuckDB analytical benchmarks."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import date
from pathlib import Path
from statistics import median

import duckdb
from sqlalchemy import text

from ledgerlens.ingestion.fetch import ROOT
from ledgerlens.repository.db import engine

SNAPSHOT_ID = "cfpb-2024-2025-2737cb4ab976"
PARQUET_PATH = ROOT / "data/processed/complaints.parquet"


def _collect_nodes(plan: dict) -> list[str]:
    nodes = [plan.get("Node Type", "Unknown")]
    for child in plan.get("Plans", []):
        nodes.extend(_collect_nodes(child))
    return nodes


def explain_query(conn, sql: str, params: dict, runs: int = 5) -> dict:
    """Run EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) and return median timing & plan."""
    timings = []
    last_plan = None
    for _ in range(runs):
        row = conn.execute(
            text(f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {sql}"), params
        ).scalar()
        plan_doc = row[0] if isinstance(row, list) else json.loads(row)[0]
        timings.append(float(plan_doc["Execution Time"]))
        last_plan = plan_doc
    root_plan = last_plan["Plan"]
    return {
        "execution_time_ms": round(median(timings), 3),
        "planning_time_ms": round(float(last_plan.get("Planning Time", 0.0)), 3),
        "shared_hit_blocks": int(root_plan.get("Shared Hit Blocks", 0)),
        "shared_read_blocks": int(root_plan.get("Shared Read Blocks", 0)),
        "actual_rows": int(root_plan.get("Actual Rows", 0)),
        "node_types": _collect_nodes(root_plan),
    }


def run_pg_explain_suite(runs: int = 5) -> dict[str, dict]:
    queries = {
        "state_quarter_filter": (
            """
            SELECT issue, count(*) AS cnt
            FROM complaints
            WHERE snapshot_id = :sid
              AND state = :state
              AND date_received >= :start
              AND date_received < :end
            GROUP BY issue
            ORDER BY cnt DESC
            """,
            {
                "sid": SNAPSHOT_ID,
                "state": "CA",
                "start": date(2025, 7, 1),
                "end": date(2025, 10, 1),
            },
        ),
        "company_date_filter": (
            """
            SELECT count(*) AS cnt
            FROM complaints
            WHERE snapshot_id = :sid
              AND company = :company
              AND date_received >= :start
              AND date_received < :end
            """,
            {
                "sid": SNAPSHOT_ID,
                "company": "CITIBANK, N.A.",
                "start": date(2025, 1, 1),
                "end": date(2025, 4, 1),
            },
        ),
        "trgm_company_ilike": (
            """
            SELECT complaint_id, company, date_received
            FROM complaints
            WHERE company ILIKE :pattern
            ORDER BY date_received, complaint_id
            LIMIT 25
            """,
            {"pattern": "%CAPITAL ONE%"},
        ),
        "keyset_cursor_page": (
            """
            SELECT complaint_id, date_received, company, issue, state
            FROM complaints
            WHERE snapshot_id = :sid
              AND (date_received, complaint_id) > (:cursor_date, :cursor_id)
            ORDER BY date_received, complaint_id
            LIMIT 25
            """,
            {
                "sid": SNAPSHOT_ID,
                "cursor_date": date(2025, 6, 15),
                "cursor_id": "1234567",
            },
        ),
    }
    results = {}
    with engine().connect() as conn:
        for name, (sql, params) in queries.items():
            results[name] = explain_query(conn, sql, params, runs=runs)
    return results


def run_pg_vs_duckdb(runs: int = 5) -> dict[str, dict]:
    if not PARQUET_PATH.exists():
        raise FileNotFoundError(f"Parquet snapshot not found at {PARQUET_PATH}")

    p = PARQUET_PATH.as_posix()
    benchmarks = {
        "rollup_state_issue": (
            """
            SELECT state, issue, count(*) AS cnt
            FROM complaints
            WHERE snapshot_id = :sid
            GROUP BY state, issue
            ORDER BY cnt DESC
            LIMIT 50
            """,
            {"sid": SNAPSHOT_ID},
            f"""
            SELECT state, issue, count(*) AS cnt
            FROM read_parquet('{p}')
            GROUP BY state, issue
            ORDER BY cnt DESC
            LIMIT 50
            """,
        ),
        "monthly_company_top20": (
            """
            SELECT to_char(date_received, 'YYYY-MM') AS month, company, count(*) AS cnt
            FROM complaints
            WHERE snapshot_id = :sid
            GROUP BY 1, 2
            ORDER BY cnt DESC
            LIMIT 20
            """,
            {"sid": SNAPSHOT_ID},
            f"""
            SELECT strftime(date_received, '%Y-%m') AS month, company, count(*) AS cnt
            FROM read_parquet('{p}')
            GROUP BY 1, 2
            ORDER BY cnt DESC
            LIMIT 20
            """,
        ),
        "ca_q2_vs_q3_2025_by_issue": (
            """
            SELECT issue,
                   count(*) FILTER (WHERE date_received >= '2025-04-01' AND date_received < '2025-07-01') AS q2,
                   count(*) FILTER (WHERE date_received >= '2025-07-01' AND date_received < '2025-10-01') AS q3
            FROM complaints
            WHERE snapshot_id = :sid AND state = 'CA'
              AND date_received >= '2025-04-01' AND date_received < '2025-10-01'
            GROUP BY issue
            ORDER BY q3 DESC
            """,
            {"sid": SNAPSHOT_ID},
            f"""
            SELECT issue,
                   count(*) FILTER (WHERE date_received >= DATE '2025-04-01' AND date_received < DATE '2025-07-01') AS q2,
                   count(*) FILTER (WHERE date_received >= DATE '2025-07-01' AND date_received < DATE '2025-10-01') AS q3
            FROM read_parquet('{p}')
            WHERE state = 'CA'
              AND date_received >= DATE '2025-04-01' AND date_received < DATE '2025-10-01'
            GROUP BY issue
            ORDER BY q3 DESC
            """,
        ),
    }

    out = {}
    duck = duckdb.connect(database=":memory:")
    try:
        with engine().connect() as pg:
            for name, (pg_sql, pg_params, duck_sql) in benchmarks.items():
                pg_times = []
                for _ in range(runs):
                    t0 = time.perf_counter()
                    pg.execute(text(pg_sql), pg_params).fetchall()
                    pg_times.append((time.perf_counter() - t0) * 1000.0)

                duck_times = []
                for _ in range(runs):
                    t0 = time.perf_counter()
                    duck.execute(duck_sql).fetchall()
                    duck_times.append((time.perf_counter() - t0) * 1000.0)

                pg_med = round(median(pg_times), 3)
                duck_med = round(median(duck_times), 3)
                out[name] = {
                    "postgres_median_ms": pg_med,
                    "duckdb_median_ms": duck_med,
                    "duckdb_speedup_x": round(pg_med / max(duck_med, 0.001), 2),
                }
    finally:
        duck.close()
    return out


def _alembic(target: str) -> None:
    alembic_bin = Path(sys.executable).parent / "alembic"
    subprocess.run(
        [str(alembic_bin), "-c", str(ROOT / "backend/alembic.ini"), "upgrade" if target == "head" else "downgrade", target],
        check=True,
    )


def render_markdown(report: dict) -> str:
    lines = [
        "# PostgreSQL & DuckDB SQL Benchmarks",
        "",
        f"Measured against frozen snapshot `{report['snapshot_id']}` (**{report['row_count']:,}** rows in PostgreSQL 17.7 and Parquet/DuckDB).",
        "",
        "## 1. PostgreSQL `EXPLAIN (ANALYZE, BUFFERS)` Before vs. After Alembic `0002`",
        "",
        "Migration `0002` adds composite B-tree indexes `(snapshot_id, state, date_received)`, `(snapshot_id, company, date_received)`, `(snapshot_id, issue, date_received)`, `(snapshot_id, date_received, complaint_id)` and `pg_trgm` GIN indexes on `company` and `issue`.",
        "",
        "| Query | Before (`0001`) ms | After (`0002`) ms | Speedup | Plan Change |",
        "|---|---:|---:|---:|---|",
    ]
    for name, b in report["explain_before"].items():
        a = report["explain_after"][name]
        speedup = round(b["execution_time_ms"] / max(a["execution_time_ms"], 0.001), 2)
        b_nodes = " -> ".join(b["node_types"][:3])
        a_nodes = " -> ".join(a["node_types"][:3])
        lines.append(
            f"| `{name}` | {b['execution_time_ms']:.3f} | {a['execution_time_ms']:.3f} | {speedup}x | `{b_nodes}` -> `{a_nodes}` |"
        )
    lines.extend(
        [
            "",
            "## 2. PostgreSQL vs. DuckDB Analytical Aggregations",
            "",
            "| Analytical Query | PostgreSQL (ms) | DuckDB (ms) | DuckDB Speedup |",
            "|---|---:|---:|---:|",
        ]
    )
    for name, m in report["pg_vs_duckdb"].items():
        lines.append(
            f"| `{name}` | {m['postgres_median_ms']:.3f} | {m['duckdb_median_ms']:.3f} | {m['duckdb_speedup_x']}x |"
        )
    lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--output-json", default=str(ROOT / "docs/benchmarks.json"))
    parser.add_argument("--output-md", default=str(ROOT / "docs/sql-benchmarks.md"))
    args = parser.parse_args()

    with engine().connect() as conn:
        row_count = int(
            conn.execute(
                text("SELECT count(*) FROM complaints WHERE snapshot_id = :sid"),
                {"sid": SNAPSHOT_ID},
            ).scalar()
        )

    _alembic("0001")
    with engine().connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        conn.execute(text("VACUUM ANALYZE complaints"))
    before = run_pg_explain_suite(runs=args.runs)

    _alembic("head")
    with engine().connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        conn.execute(text("VACUUM ANALYZE complaints"))
    after = run_pg_explain_suite(runs=args.runs)
    pg_vs_duckdb = run_pg_vs_duckdb(runs=args.runs)

    report = {
        "snapshot_id": SNAPSHOT_ID,
        "row_count": row_count,
        "runs_per_query": args.runs,
        "explain_before": before,
        "explain_after": after,
        "pg_vs_duckdb": pg_vs_duckdb,
    }
    Path(args.output_json).write_text(json.dumps(report, indent=2) + "\n")
    Path(args.output_md).write_text(render_markdown(report))
    print(f"Wrote {args.output_json} and {args.output_md}")


if __name__ == "__main__":
    main()
