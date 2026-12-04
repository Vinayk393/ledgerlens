"""Independent checks for development recordings; NOT model evaluation scores."""

import json
from pathlib import Path

import duckdb

from ledgerlens.agent.protocol import validate_final


def validate_recording(record, parquet: Path, intended_scope=None, kind="numeric"):
    con = duckdb.connect()
    checks = {
        "snapshot_consistent": True,
        "tool_results_match_duckdb": True,
        "evidence_references_resolve": True,
        "intended_scope_used": True,
        "numeric_quantities_checked": True,
    }
    notes = []
    if record["status"] != "completed":
        return {
            "checks": {},
            "text_support_review": "No validated final answer. Actual execution failure retained.",
            "notes": [record.get("error", {}).get("message", "Execution failed.")],
            "classification": "execution_failure",
        }
    try:
        validate_final(json.dumps(record["final"], allow_nan=False), record["evidence"])
    except ValueError as exc:
        checks["evidence_references_resolve"] = False
        notes.append(str(exc))
    scopes = []

    def where(filters):
        clauses = [
            "snapshot_id = ?",
            "date_received >= CAST(? AS DATE)",
            "date_received < CAST(? AS DATE)",
        ]
        params = [str(parquet), record["snapshot_id"], filters["start"], filters["end"]]
        for key in ("state", "company", "issue"):
            if filters.get(key):
                if key == "state" and filters[key] == "MISSING":
                    clauses.append("state IS NULL")
                else:
                    clauses.append(f"{key} = ?")
                    params.append(filters[key])
        return " AND ".join(clauses), params

    def count(filters):
        sql, params = where(filters)
        return con.execute(
            "SELECT count(DISTINCT complaint_id) FROM read_parquet(?) WHERE " + sql,
            params,
        ).fetchone()[0]

    for event in record["events"]:
        if event["error"]:
            continue
        result = event["result"]
        name = event["name"]
        filters = result["normalized_filters"]
        checks["snapshot_consistent"] &= result["snapshot_id"] == record["snapshot_id"]
        try:
            if name == "compare_periods":
                scopes.append(filters)
                a, b = count(filters["a"]), count(filters["b"])
                assert (
                    result["denominator"]["a"] == a
                    and result["denominator"]["b"] == b
                    and result["denominator"]["difference"] == b - a
                )
                for row in result["rows"]:
                    ra = count({**filters["a"], "issue": row["issue"]})
                    rb = count({**filters["b"], "issue": row["issue"]})
                    assert (row["a"], row["b"], row["difference"]) == (ra, rb, rb - ra)
                    assert row["share_a"] == (ra / a if a else None)
                    assert row["share_b"] == (rb / b if b else None)
            elif name == "aggregate_complaints":
                scopes.append(filters)
                assert result["denominator"]["count"] == count(filters)
                group = event["arguments"].get("group_by", "state")
                field = "strftime(date_received,'%Y-%m')" if group == "month" else group
                assert group in ("state", "issue", "company", "month")
                sql, params = where(filters)
                oracle = dict(
                    con.execute(
                        f"SELECT {field},count(*) FROM read_parquet(?) WHERE "
                        + sql
                        + " GROUP BY 1",
                        params,
                    ).fetchall()
                )
                for row in result["rows"]:
                    assert row["count"] == oracle[row["group"]]
                    total = result["denominator"]["count"]
                    assert row["share"] == (row["count"] / total if total else None)
            elif name == "list_complaints":
                f = filters["filters"]
                sql, params = where(f)
                expected = con.execute(
                    "SELECT complaint_id FROM read_parquet(?) WHERE "
                    + sql
                    + " ORDER BY date_received DESC,complaint_id DESC LIMIT ?",
                    params + [filters["limit"]],
                ).fetchall()
                assert [r["complaint_id"] for r in result["rows"]] == [
                    r[0] for r in expected
                ]
                assert result["denominator"]["count"] == count(f)
            elif name == "get_complaint":
                row = con.execute(
                    "SELECT complaint_id,company,issue,state,company_response,CAST(date_received AS VARCHAR) FROM read_parquet(?) WHERE snapshot_id=? AND complaint_id=?",
                    [str(parquet), record["snapshot_id"], filters["complaint_id"]],
                ).fetchone()
                if row:
                    r = result["rows"][0]
                    assert (
                        r["complaint_id"],
                        r["company"],
                        r["issue"],
                        r["state"],
                        r["company_response"],
                        r["date_received"],
                    ) == row
                    assert (
                        r["source_url"]
                        == f"https://www.consumerfinance.gov/data-research/consumer-complaints/search/detail/{row[0]}"
                    )
                else:
                    assert result["rows"] == []
            elif name == "search_narratives":
                assert (
                    con.execute(
                        "SELECT count(narrative) FROM read_parquet(?)", [str(parquet)]
                    ).fetchone()[0]
                    == 0
                )
                assert (
                    result["denominator"]["available_narratives"] == 0
                    and result["rows"] == []
                )
        except (AssertionError, KeyError, TypeError) as exc:
            checks["tool_results_match_duckdb"] = False
            notes.append(f"{name}: reference mismatch ({type(exc).__name__})")
    if intended_scope and kind in ("comparison", "numeric"):

        def matches(f):
            if kind == "comparison":
                return all(
                    f.get(p, {}).get("start") == intended_scope[p][0]
                    and f[p].get("end") == intended_scope[p][1]
                    and all(
                        f[p].get(k) == intended_scope.get(k)
                        for k in ("state", "company", "issue")
                    )
                    for p in ("a", "b")
                )
            return (
                f.get("start") == intended_scope["start"]
                and f.get("end") == intended_scope["end"]
                and all(
                    f.get(k) == intended_scope.get(k)
                    for k in ("state", "company", "issue")
                )
            )

        checks["intended_scope_used"] = any(matches(f) for f in scopes)
        checks["numeric_quantities_checked"] = bool(
            [q for c in record["final"]["claims"] for q in c.get("quantities", [])]
        )
    if intended_scope and intended_scope.get("examples_required"):
        listings = [
            e["result"]
            for e in record["events"]
            if e["name"] == "list_complaints" and not e["error"]
        ]
        ids = {r["complaint_id"] for result in listings for r in result["rows"]}
        inspected = [
            r
            for e in record["events"]
            if e["name"] == "get_complaint" and not e["error"]
            for r in e["result"]["rows"]
        ]
        checks["requested_examples_inspected"] = bool(ids) and any(
            r["complaint_id"] in ids for r in inspected
        )
        checks["example_scope_matches"] = all(
            result["normalized_filters"]["filters"].get("state")
            == intended_scope.get("state")
            and result["normalized_filters"]["filters"].get("company")
            == intended_scope.get("company")
            and [
                result["normalized_filters"]["filters"]["start"],
                result["normalized_filters"]["filters"]["end"],
            ]
            == intended_scope["b"]
            for result in listings
        )
    if kind == "comparison":
        checks["comparison_total_cited"] = any(
            q["field"] == "denominator.difference"
            for c in record["final"]["claims"]
            for q in c.get("quantities", [])
        )
    if intended_scope and intended_scope.get("examples_required"):
        cited = {ref for c in record["final"]["claims"] for ref in c["evidence_ids"]}
        checks["inspected_example_cited"] = any(
            record["evidence"].get(ref, {}).get("tool") == "get_complaint"
            for ref in cited
        )
    con.close()
    if kind == "clarification":
        checks["intended_scope_used"] = record["final"]["status"] == "clarification"
    if kind == "unsupported":
        checks["intended_scope_used"] = record["final"]["status"] == "unsupported"
    return {
        "checks": checks,
        "text_support_review": "Not human-reviewed. Reference checks verify tool numbers, scope and references; they do not establish semantic support for every sentence.",
        "notes": notes,
        "classification": "reference_checked"
        if all(checks.values())
        else "needs_review",
    }
