"""Optional manual annotations, bound to actual run IDs; never fabricate reviews."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ManualReview(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    case_id: str
    model: Literal["structured-workflow", "qwen3:4b", "qwen3:8b"]
    run_id: str
    reviewer: str | None = Field(None, max_length=100)
    reviewed_at: str | None = None
    full_task_success: bool | None = None
    evidence_support: Literal["supported", "unsupported", "not_applicable"] | None = (
        None
    )
    notes: str | None = Field(None, max_length=3000)

    @property
    def complete(self):
        if not (
            self.reviewer
            and self.reviewer.strip()
            and self.reviewed_at
            and self.evidence_support
            and self.full_task_success is not None
            and self.notes
            and self.notes.strip()
        ):
            return False
        timestamp = datetime.fromisoformat(self.reviewed_at.replace("Z", "+00:00"))
        if timestamp.tzinfo is None:
            raise ValueError("Manual review timestamp needs a timezone")
        return True


class ReviewSet(BaseModel):
    model_config = ConfigDict(extra="forbid")
    corpus_sha256: str
    reviews: list[ManualReview]


def load_reviews(path, corpus_sha256):
    if not path.exists():
        return {}
    data = ReviewSet.model_validate_json(path.read_text())
    if data.corpus_sha256 != corpus_sha256:
        raise ValueError("Manual reviews belong to another case manifest")
    result = {}
    for r in data.reviews:
        key = (r.model, r.case_id, r.run_id)
        if key in result:
            raise ValueError("Duplicate completed review")
        if r.complete:
            result[key] = r.model_dump()
    return result


def review_summary(predictions, reviews, expected=60):
    selected = [
        reviews[(p["model"], p["case_id"], p["record"]["id"])]
        for p in predictions
        if (p["model"], p["case_id"], p["record"]["id"]) in reviews
    ]
    result = {
        "human_reviewed": len(selected),
        "full_task_success": None,
        "evidence_support": None,
    }
    if len(predictions) == expected and len(selected) == expected:
        result["full_task_success"] = {
            "passed": sum(r["full_task_success"] for r in selected),
            "total": expected,
        }
        assessed = [r for r in selected if r["evidence_support"] != "not_applicable"]
        result["evidence_support"] = {
            "supported": sum(r["evidence_support"] == "supported" for r in assessed),
            "assessed": len(assessed),
            "not_applicable": expected - len(assessed),
        }
    return result


def main():
    import json

    from ledgerlens.agent.runtime import atomic_json
    from ledgerlens.ingestion.fetch import ROOT

    index = json.loads((ROOT / "frontend/public/data/evaluations.json").read_text())
    rows = []
    for c in index["cases"]:
        detail = json.loads(
            (ROOT / "frontend/public" / c["artifact"].removeprefix("/")).read_text()
        )
        rows.append(
            ManualReview(
                case_id=c["case_id"], model=c["model"], run_id=detail["record"]["id"]
            ).model_dump()
        )
    path = ROOT / "data/evaluation/reviews.template.json"
    atomic_json(path, {"corpus_sha256": index["case_sha256"], "reviews": rows})
    print(
        f"Prepared {len(rows)} unreviewed entries in {path}. No reviewer, approval or score has been filled."
    )


if __name__ == "__main__":
    main()
