"""Prepare inspectable local evaluation evidence; no deployment or invented scores."""

import hashlib
import json
import statistics
from collections import Counter
from datetime import datetime, timezone

from ledgerlens.agent.protocol import PROMPT_VERSION
from ledgerlens.evaluation.metrics import summarize
from ledgerlens.evaluation.reviews import load_reviews, review_summary
from ledgerlens.export.investigations import RUN_FIELDS, public_request
from ledgerlens.export.public import write
from ledgerlens.ingestion.fetch import ROOT

RECORDED_STUDIES = {
    "structured-workflow": "ledgerlens-native-v20",
    "qwen3:4b": "ledgerlens-native-v20",
    "qwen3:8b": "ledgerlens-native-v21",
}


def main():
    manifest = json.loads((ROOT / "data/evaluation/cases.json").read_text())
    cases = {c["id"]: c for c in manifest["cases"]}
    reviews = load_reviews(ROOT / "data/evaluation/reviews.json", manifest["sha256"])
    out = ROOT / "frontend/public/data"
    expected_models = list(RECORDED_STUDIES)
    selected = {}
    experiments = ROOT / "data/evaluation/experiments"
    for folder in sorted(experiments.iterdir(), key=lambda p: p.stat().st_mtime):
        config = json.loads((folder / "configuration.json").read_text())
        if (
            config.get("scoring_version") != "ledgerlens-experiment-v3"
            or config["corpus_sha256"] != manifest["sha256"]
            or config["prompt_version"] not in RECORDED_STUDIES.values()
            or config["split"] != "all"
            or config["case_ids"]
            or config["repeats"] != 1
        ):
            continue
        for model in config["models"]:
            if RECORDED_STUDIES.get(model) != config["prompt_version"]:
                continue
            predictions = []
            for path in sorted(folder.glob(model.replace(":", "-") + "-*.json")):
                prediction = json.loads(path.read_text())
                if prediction.get("case_id") in cases:
                    predictions.append(prediction)
            if predictions:
                selected[model] = (folder, config, predictions)
    summaries = []
    all_cases = []
    for model in expected_models:
        item = selected.get(model)
        if not item:
            summaries.append(
                {
                    "model": model,
                    "completed": 0,
                    "expected": 60,
                    "status": "not_run",
                    "full_task_success": None,
                }
            )
            continue
        folder, config, predictions = item
        complete = len({p["case_id"] for p in predictions}) == 60
        summary = {
            "model": model,
            "prompt_version": config["prompt_version"],
            "completed": len(predictions),
            "expected": 60,
            "status": "complete_unreviewed" if complete else "incomplete",
            "full_task_success": None,
            "human_evidence_support": "unreviewed",
            "configuration": f"/data/evaluation/{folder.name}-configuration.json",
        }
        write(out / f"evaluation/{folder.name}-configuration.json", config)
        # Summaries are available only for a complete fixed set, never partial scores.
        if complete:
            summary.update(
                median_latency_ms=statistics.median(
                    p["record"]["elapsed_ms"] for p in predictions
                ),
                median_tokens=statistics.median(
                    p["record"]["token_usage"] for p in predictions
                ),
                invalid_calls=sum(
                    p["record"]["invalid_calls_or_outputs"] for p in predictions
                ),
                automatic_checks_pass=sum(
                    p["scoring"]["automatic_checks_pass"] for p in predictions
                ),
                failures=dict(
                    Counter(
                        p["scoring"]["failure_category"]
                        for p in predictions
                        if p["scoring"]["failure_category"]
                    )
                ),
            )
        summary["metrics"] = summarize(predictions, cases)
        summary.update(review_summary(predictions, reviews))
        if complete and summary["human_reviewed"] == 60:
            summary["status"] = "complete_reviewed"
        summaries.append(summary)
        for p in predictions:
            record = {k: v for k, v in p["record"].items() if k in RUN_FIELDS}
            record["model_requests"] = [
                public_request(r) for r in record["model_requests"]
            ]
            c = cases[p["case_id"]]
            review = reviews.get((p["model"], c["id"], record["id"]))
            artifact = {**p, "record": record, "case": c, "human_review": review}
            if review:
                artifact["scoring"] = {
                    **p["scoring"],
                    "full_task_success": review["full_task_success"],
                    "human_evidence_support": review["evidence_support"],
                }
            name = f"{model.replace(':', '-')}-{c['id']}.json"
            write(out / "evaluation/cases" / name, artifact)
            all_cases.append(
                {
                    "case_id": c["id"],
                    "model": model,
                    "kind": c["kind"],
                    "split": c["split"],
                    "question": c["question"],
                    "status": record["status"],
                    "outcome": record["final"]["status"]
                    if record["final"]
                    else "execution_failed",
                    "automatic_checks_pass": p["scoring"]["automatic_checks_pass"],
                    "latency_ms": record["elapsed_ms"],
                    "tokens": record["token_usage"],
                    "failure_category": p["scoring"]["failure_category"],
                    "artifact": "/data/evaluation/cases/" + name,
                }
            )
    write(out / "evaluation/case-manifest.json", manifest)
    review_count = sum(m.get("human_reviewed", 0) for m in summaries)
    review_path = ROOT / "data/evaluation/reviews.json"
    index = {
        "review_set_sha256": hashlib.sha256(review_path.read_bytes()).hexdigest()
        if review_path.exists()
        else None,
        "status": "recorded_public_export",
        "publication_status": "published",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "snapshot_id": manifest["snapshot_id"],
        "case_version": manifest["version"],
        "case_sha256": manifest["sha256"],
        "review_status": (
            f"Manual review annotations: {review_count} recorded predictions. Full-task and evidence-support scores appear only for complete 60-case workflows with complete reviews."
            if review_count
            else "Human evidence-support labels unreviewed. Full-task accuracy and evidence-support scores withheld."
        ),
        "recorded_prompt_versions": RECORDED_STUDIES,
        "current_prompt_version": PROMPT_VERSION,
        "metric_definition": "The structured baseline and Qwen3 4B use prompt v20; Qwen3 8B uses v21, which forwards tool failures into model observations. The recorded 4B runtime is Ollama 0.30.10 and the 8B runtime is 0.40.21. Their automatic-check counts are descriptive, not a controlled model-size comparison. Checks cover expected behavior, intended scope, DuckDB reference numbers, resolvable citations and required claims. They are not human-reviewed full-task success.",
        "sampling": "One fixed-seed sample per case. No pass@3 or pass^3 estimate from single samples.",
        "baseline_input": "Structured workflow receives explicit user form filters and shared capability checks; agents receive the question. The baseline does not extract analysis filters from natural language.",
        "models": summaries,
        "cases": all_cases,
    }
    write(out / "evaluations.json", index)
    # Remove only obsolete generated exports, never original local predictions.
    selected_paths = {
        str((out.parent / c["artifact"].removeprefix("/")).resolve()) for c in all_cases
    }
    for obsolete in (out / "evaluation/cases").glob("*.json"):
        if str(obsolete.resolve()) not in selected_paths:
            obsolete.unlink()
    selected_configs = {
        m["configuration"].rsplit("/", 1)[-1]
        for m in summaries
        if m.get("configuration")
    }
    for obsolete in (out / "evaluation").glob("*-configuration.json"):
        if obsolete.name not in selected_configs:
            obsolete.unlink()

    print(
        json.dumps({"models": summaries, "case_predictions": len(all_cases)}, indent=2)
    )


if __name__ == "__main__":
    main()
