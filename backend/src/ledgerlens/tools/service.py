"""Shared parameterized SQLAlchemy analytical functions; no arbitrary model SQL."""

import hashlib
import json

from sqlalchemy import func, select

from ledgerlens.repository.models import Complaint as C
from ledgerlens.repository.models import Snapshot
from ledgerlens.tools.schemas import (
    AggregateArgs,
    CompareArgs,
    GetArgs,
    ListArgs,
    SearchArgs,
)

LIMITATIONS = [
    "Complaint counts are recorded volume, not customer complaint rates, company quality, or causation.",
    "Narratives are unavailable in this snapshot: upstream removed them in September 2026.",
]


class Tools:
    def __init__(self, engine, snapshot_id=None):
        self.engine = engine
        with engine.connect() as c:
            if snapshot_id is None:
                ids = c.scalars(select(Snapshot.id)).all()
                if len(ids) != 1:
                    raise ValueError(
                        "Specify snapshot_id when database has zero or multiple snapshots"
                    )
                snapshot_id = ids[0]
            row = (
                c.execute(select(Snapshot).where(Snapshot.id == snapshot_id))
                .mappings()
                .first()
            )
            if row is None:
                raise ValueError("Unknown snapshot")
        self.snapshot_id = snapshot_id

    def where(self, f):
        clauses = [
            C.snapshot_id == self.snapshot_id,
            C.date_received >= f.start,
            C.date_received < f.end,
        ]
        if f.state:
            clauses.append(
                C.state.is_(None) if f.state == "MISSING" else C.state == f.state
            )
        for k in ("company", "issue"):
            if getattr(f, k):
                clauses.append(getattr(C, k) == getattr(f, k))
        return clauses

    def envelope(self, name, filters, rows, denominator, warnings=None):
        payload = {
            "snapshot_id": self.snapshot_id,
            "tool": name,
            "normalized_filters": filters,
            "metric_definitions": {
                "count": "Distinct complaint IDs received in [start, end), exact original product label Credit card.",
                "share": "Group count / all matching complaints in the same period.",
                "change": "Period B minus period A.",
                "percentage_change": "100 × (B − A) / A; null when A is zero.",
                "contribution": "Issue difference, additive to total difference; descriptive, not causal.",
            },
            "rows": rows,
            "denominator": denominator,
            "warnings": LIMITATIONS + (warnings or []),
        }
        prefix = hashlib.sha256(
            json.dumps(payload, sort_keys=True, default=str, allow_nan=False).encode()
        ).hexdigest()[:16]
        payload["evidence_ids"] = [
            f"{self.snapshot_id}:{prefix}:{i}" for i in range(max(1, len(rows)))
        ]
        for i, row in enumerate(rows):
            row["evidence_id"] = payload["evidence_ids"][i]
        return payload

    def aggregate_complaints(self, args: AggregateArgs):
        f = args.filters
        group = (
            func.substr(
                func.cast(C.date_received, __import__("sqlalchemy").String), 1, 7
            )
            if args.group_by == "month"
            else getattr(C, args.group_by)
        )
        with self.engine.connect() as con:
            total = con.scalar(
                select(func.count()).select_from(C).where(*self.where(f))
            )
            result = (
                con.execute(
                    select(group.label("group"), func.count().label("count"))
                    .where(*self.where(f))
                    .group_by(group)
                    .order_by(func.count().desc(), group)
                    .limit(args.limit)
                )
                .mappings()
                .all()
            )
        rows = [
            {
                "group": r["group"],
                "count": r["count"],
                "share": r["count"] / total if total else None,
            }
            for r in result
        ]
        warnings = (
            []
            if total
            else [
                "No matching complaints. Check exact labels; unknown companies/categories return zero."
            ]
        )
        if sum(r["count"] for r in rows) < total:
            warnings.append(
                "Group rows limited; denominator includes all matching complaints."
            )
        return self.envelope(
            "aggregate_complaints",
            f.model_dump(mode="json"),
            rows,
            {
                "count": total,
                "scope": "all matching complaints including missing geography",
            },
            warnings,
        )

    def compare_periods(self, args: CompareArgs):
        a = self.aggregate_complaints(
            AggregateArgs(filters=args.a, group_by="issue", limit=100)
        )
        b = self.aggregate_complaints(
            AggregateArgs(filters=args.b, group_by="issue", limit=100)
        )
        ac = {r["group"]: r["count"] for r in a["rows"]}
        bc = {r["group"]: r["count"] for r in b["rows"]}
        ta, tb = a["denominator"]["count"], b["denominator"]["count"]
        rows = []
        for k in sorted(ac.keys() | bc.keys()):
            x, y = ac.get(k, 0), bc.get(k, 0)
            rows.append(
                {
                    "issue": k,
                    "a": x,
                    "b": y,
                    "difference": y - x,
                    "share_a": x / ta if ta else None,
                    "share_b": y / tb if tb else None,
                    "percentage_change": 100 * (y - x) / x if x else None,
                }
            )
        rows.sort(key=lambda r: (-abs(r["difference"]), r["issue"]))
        return self.envelope(
            "compare_periods",
            args.model_dump(mode="json"),
            rows,
            {
                "a": ta,
                "b": tb,
                "difference": tb - ta,
                "percentage_change": 100 * (tb - ta) / ta if ta else None,
            },
            ["Percentage change is undefined where period A is zero."]
            if not ta
            else [],
        )

    def search_narratives(self, args: SearchArgs):
        # Preserve tool contract without inventing removed source text.
        return self.envelope(
            "search_narratives",
            args.model_dump(mode="json"),
            [],
            {"available_narratives": 0, "scope": "entire snapshot"},
            [
                "Narrative search cannot be performed on this snapshot. No text was inferred from issue labels."
            ],
        )

    def get_complaint(self, args: GetArgs):
        with self.engine.connect() as con:
            row = (
                con.execute(
                    select(C.__table__).where(
                        C.snapshot_id == self.snapshot_id,
                        C.complaint_id == args.complaint_id,
                    )
                )
                .mappings()
                .first()
            )
        rows = []
        if row:
            item = dict(row)
            item["date_received"] = item["date_received"].isoformat()
            item["source_url"] = (
                f"https://www.consumerfinance.gov/data-research/consumer-complaints/search/detail/{args.complaint_id}"
            )
            rows = [item]
        return self.envelope(
            "get_complaint",
            args.model_dump(),
            rows,
            {"records": len(rows)},
            [] if rows else ["Complaint ID not found in this snapshot."],
        )

    def list_complaints(self, args: ListArgs):
        with self.engine.connect() as con:
            total = con.scalar(
                select(func.count()).select_from(C).where(*self.where(args.filters))
            )
            records = (
                con.execute(
                    select(C.complaint_id, C.date_received, C.company, C.issue, C.state)
                    .where(*self.where(args.filters))
                    .order_by(C.date_received.desc(), C.complaint_id.desc())
                    .limit(args.limit)
                )
                .mappings()
                .all()
            )
        rows = [
            {**dict(r), "date_received": r["date_received"].isoformat()}
            for r in records
        ]
        return self.envelope(
            "list_complaints",
            args.model_dump(mode="json"),
            rows,
            {"count": total, "returned": len(rows), "scope": "all matching complaints"},
            [
                "Examples are the most recent matching records, ID descending as tie breaker. This bounded selection is not representative."
            ],
        )

    def dispatch(self, name, args):
        schema = SCHEMAS.get(name)
        if schema is None:
            raise ValueError("Unknown analytical tool")
        return getattr(self, name)(schema.model_validate(args))


SCHEMAS = {
    "aggregate_complaints": AggregateArgs,
    "compare_periods": CompareArgs,
    "search_narratives": SearchArgs,
    "get_complaint": GetArgs,
    "list_complaints": ListArgs,
}
