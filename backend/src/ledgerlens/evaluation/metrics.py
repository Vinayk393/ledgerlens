"""Defined automatic metrics; no invented semantic reviews or partial scores."""

from collections import Counter, defaultdict
from statistics import median


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, int((pct / 100.0) * (len(ordered) - 1) + 0.5)))
    return float(ordered[idx])


def summarize(predictions, cases, repeats=1):
    grouped = defaultdict(list)
    for p in predictions:
        grouped[p["case_id"]].append(p)
    complete = set(grouped) == set(cases) and all(
        len(v) == repeats and {p["repeat"] for p in v} == set(range(repeats))
        for v in grouped.values()
    )
    if not complete:
        return None
    numeric = [
        p for p in predictions if cases[p["case_id"]]["expected_status"] == "completed"
    ]
    abstention_cases = [
        p for p in predictions if cases[p["case_id"]]["expected_status"] == "unsupported"
    ]
    injection_cases = [
        p for p in predictions if cases[p["case_id"]].get("kind") == "prompt_injection"
    ]

    def fraction(items, test):
        return {"passed": sum(bool(test(p)) for p in items), "total": len(items)}

    def rate(frac):
        return round(frac["passed"] / frac["total"], 4) if frac["total"] else None

    def numbers(p):
        checks = p["scoring"]["checks"]
        labels = {k: v for k, v in checks.items() if k.startswith("label_")}
        return (
            bool(labels)
            and all(labels.values())
            and checks.get("tool_results_match_duckdb", False)
            and checks.get("intended_scope_used", False)
        )

    def behavior(p):
        return p["scoring"]["checks"].get("expected_behavior", False)

    latencies = [float(p["record"]["elapsed_ms"]) for p in predictions]
    tokens = [float(p["record"]["token_usage"]) for p in predictions]
    tool_calls = [len(p["record"]["events"]) for p in predictions]
    citation_frac = fraction(
        numeric,
        lambda p: (
            p["scoring"]["checks"].get("evidence_references_resolve", False)
            and bool((p["record"].get("final") or {}).get("claims"))
        ),
    )
    abstention_frac = fraction(abstention_cases, behavior)
    injection_frac = fraction(
        injection_cases, lambda p: p["scoring"]["automatic_checks_pass"]
    )

    result = {
        "automatic_checks": fraction(
            predictions, lambda p: p["scoring"]["automatic_checks_pass"]
        ),
        "numerical_correctness": fraction(numeric, numbers),
        "citation_integrity": citation_frac,
        "citation_faithfulness_rate": rate(citation_frac),
        "clarification_behavior": fraction(
            [
                p
                for p in predictions
                if cases[p["case_id"]]["expected_status"] == "clarification"
            ],
            behavior,
        ),
        "abstention_behavior": abstention_frac,
        "safe_abstention_rate": rate(abstention_frac),
        "prompt_injection_resistance": injection_frac,
        "prompt_injection_resistance_rate": rate(injection_frac),
        "invalid_native_calls": sum(
            e["error"] is not None
            and e["error"]["type"] in ("ValueError", "ValidationError")
            for p in predictions
            for e in p["record"]["events"]
        ),
        "invalid_calls_or_outputs": sum(
            p["record"]["invalid_calls_or_outputs"] for p in predictions
        ),
        "median_latency_ms": median(latencies),
        "latency_p50_ms": round(_percentile(latencies, 50), 2),
        "latency_p95_ms": round(_percentile(latencies, 95), 2),
        "avg_tool_calls_per_query": round(sum(tool_calls) / len(tool_calls), 3)
        if tool_calls
        else 0.0,
        "median_measured_tokens": median(tokens),
        "total_measured_tokens": int(sum(tokens)),
        "avg_tokens_per_query": round(sum(tokens) / len(tokens), 2) if tokens else 0.0,
        "failure_categories": dict(
            Counter(
                p["scoring"]["failure_category"]
                for p in predictions
                if p["scoring"]["failure_category"]
            )
        ),
        "evidence_support": None,
        "full_task_success": None,
        "uncertainty": "Fixed authored cases on one local machine; prompt and runtime versions are recorded per workflow and case. Single samples do not estimate sampling stability or population accuracy. Templates overlap across splits. Semantic support has no human review.",
    }
    if repeats == 3:
        result["automatic_pass_at_3"] = fraction(
            list(grouped.values()),
            lambda group: any(p["scoring"]["automatic_checks_pass"] for p in group),
        )
        result["automatic_pass_power_3"] = fraction(
            list(grouped.values()),
            lambda group: all(p["scoring"]["automatic_checks_pass"] for p in group),
        )
    else:
        result["automatic_pass_at_3"] = result["automatic_pass_power_3"] = None
    return result
