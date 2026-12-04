"""Prepare local static recording artifacts. This command NEVER deploys them."""

import copy
import json

from ledgerlens.evaluation.recording_checks import validate_recording
from ledgerlens.export.public import write
from ledgerlens.ingestion.fetch import ROOT

# Explicit top-level allowlist: no model prose from rejected intermediate turns,
# private reasoning, credentials, prompts or unrelated local files are exported.
RUN_FIELDS = {
    "id",
    "snapshot_id",
    "question",
    "status",
    "created_at",
    "settings",
    "prompt_version",
    "prompt_sha256",
    "events",
    "model_requests",
    "evidence",
    "review_status",
    "final",
    "capability_check",
    "model_final",
    "model_ballot",
    "provenance",
    "memory",
    "elapsed_ms",
    "token_usage",
    "invalid_calls_or_outputs",
    "error",
    "persistence_warnings",
}
REQUEST_FIELDS = {
    "phase",
    "duration_ms",
    "prompt_tokens",
    "generated_tokens",
    "done_reason",
    "private_thinking_discarded",
    "selection",
    "validation_error",
    "request_sha256",
    "requested_num_predict",
    "think",
}


def public_request(request):
    result = {k: copy.deepcopy(v) for k, v in request.items() if k in REQUEST_FIELDS}
    selected = result.get("selection")
    if selected and selected.get("action") == "finish":
        result["selection"] = {"action": "finish", "arguments": {}}
        if selected.get("arguments"):
            result["unvalidated_intermediate_prose_discarded"] = True
    return result


def prepare_record(record, scope=None, kind="numeric"):
    result = {k: copy.deepcopy(v) for k, v in record.items() if k in RUN_FIELDS}
    result["model_requests"] = [
        public_request(request) for request in result["model_requests"]
    ]
    result["validation"] = validate_recording(
        result, ROOT / "data/processed/complaints.parquet", scope, kind
    )
    result["review_status"] = result["validation"]["classification"]
    return result


def main():
    batch_path = ROOT / "data/recording-batch.json"
    if not batch_path.exists():
        raise ValueError("No real recording batch exists; refusing to fabricate runs")
    batch = json.loads(batch_path.read_text())
    # Keep the latest actual attempt per authored development question; retain all
    # earlier attempts locally. A selected earlier failure is added explicitly.
    latest = {item["recipe_id"]: item for item in batch["attempts"]}
    selections = sorted(
        latest.values(), key=lambda item: item["recipe_id"] != "ca-core"
    )
    earlier = ROOT / "data/runs/eb8b03de-7f47-471a-9803-38e3804ed09d.json"
    if earlier.exists():
        selections.append(
            {
                "run_id": earlier.stem,
                "title": "Earlier bounded-generation failure",
                "kind": "failure",
                "intended_scope": None,
            }
        )
    out = ROOT / "frontend/public/data"
    summaries = []
    for item in selections:
        source = ROOT / "data/runs" / f"{item['run_id']}.json"
        record = prepare_record(
            json.loads(source.read_text()), item["intended_scope"], item["kind"]
        )
        record["title"] = item["title"]
        record["kind"] = item["kind"]
        artifact = write(out / f"investigations/{record['id']}.json", record)
        summaries.append(
            {
                k: record[k]
                for k in (
                    "id",
                    "question",
                    "status",
                    "created_at",
                    "elapsed_ms",
                    "review_status",
                    "title",
                    "kind",
                )
            }
        )
        summaries[-1].update(
            model=record["settings"]["model"],
            outcome=record["final"]["status"]
            if record["final"]
            else "execution_failed",
            artifact=artifact,
        )
    index = {
        "status": "recorded_local_draft",
        "publication_status": "unpublished",
        "reason": "Actual development model runs. Reference-checked where indicated; not human-reviewed and not a held-out evaluation.",
        "snapshot_id": summaries
        and json.loads((ROOT / "data/processed/manifest.json").read_text())[
            "snapshot_id"
        ],
        "runs": summaries,
    }
    metadata = write(out / "investigations.json", index)
    selected_ids = {r["id"] for r in summaries}
    for obsolete in (out / "investigations").glob("*.json"):
        if obsolete.stem not in selected_ids:
            obsolete.unlink()  # Regenerable artifacts only; original local runs are retained.

    print(
        json.dumps(
            {
                "recordings": len(summaries),
                "index_bytes": metadata["bytes"],
                "largest_recording_bytes": max(
                    (r["artifact"]["bytes"] for r in summaries), default=0
                ),
                "outcomes": [
                    {k: r[k] for k in ("title", "outcome", "review_status")}
                    for r in summaries
                ],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
