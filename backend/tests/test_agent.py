"""Synthetic protocol fixtures verify software, never real-model accuracy."""

import asyncio
import json

import httpx
import pytest

from ledgerlens.agent.protocol import inline_schema, register_evidence, validate_final
from ledgerlens.agent.runtime import Agent, Settings, strict_loads
from ledgerlens.tools.schemas import CompareArgs, Filters, GetArgs


@pytest.fixture(autouse=True)
def isolated_run_lock(tmp_path, monkeypatch):
    monkeypatch.setattr("ledgerlens.agent.runtime.ROOT", tmp_path)


class MemoryAgent(Agent):
    def save(self, record):
        self.saved = json.loads(json.dumps(record, allow_nan=False))


def mock_runtime(responses):
    def handle(request):
        path = request.url.path
        if path == "/api/tags":
            return httpx.Response(
                200, json={"models": [{"name": "qwen3:4b", "digest": "TEST_ONLY"}]}
            )
        if path == "/api/ps":
            return httpx.Response(200, json={"models": []})
        if path == "/api/show":
            return httpx.Response(
                200, json={"details": {"quantization_level": "TEST_ONLY"}}
            )
        if path == "/api/version":
            return httpx.Response(200, json={"version": "TEST_ONLY"})
        if path == "/api/chat":
            item = responses.pop(0)
            if "message" in item:
                return httpx.Response(200, json=item)
            return httpx.Response(
                200,
                json={
                    "message": item,
                    "prompt_eval_count": 100,
                    "eval_count": 20,
                    "done_reason": "stop",
                },
            )
        raise AssertionError(path)

    return httpx.MockTransport(handle)


def decision(action="finish", args=None):
    return {
        "role": "assistant",
        "content": json.dumps({"action": action, "arguments": args or {}}),
    }


def final_message(ref="E2"):
    return {
        "role": "assistant",
        "content": json.dumps(
            {"status": "completed", "reason": "none", "claims": {"record:" + ref: True}}
        ),
        "thinking": "PRIVATE_THINKING_MUST_NOT_BE_SAVED",
    }


@pytest.mark.asyncio
async def test_native_call_and_resolved_evidence(tools):
    expected = tools.get_complaint(GetArgs(complaint_id="1"))
    responses = [
        decision("get_complaint", {"complaint_id": "1"}),
        {
            "role": "assistant",
            "tool_calls": [
                {
                    "function": {
                        "name": "get_complaint",
                        "arguments": {"complaint_id": "1"},
                    }
                }
            ],
            "thinking": "PRIVATE_THINKING_MUST_NOT_BE_SAVED",
        },
        final_message(),
    ]
    result = await MemoryAgent(tools, transport=mock_runtime(responses)).run(
        "TEST FIXTURE complaint 1"
    )
    assert result["status"] == "completed" and result["token_usage"] == 360
    assert result["events"][0]["result"] == expected
    assert result["evidence"]["E2"]["row"]["complaint_id"] == "1"
    assert "PRIVATE_THINKING" not in json.dumps(result)
    assert result["model_requests"][1]["private_thinking_discarded"] is True
    assert "response" not in result["model_requests"][0]


@pytest.mark.asyncio
async def test_unknown_citation_rejected(tools):
    result = await MemoryAgent(
        tools,
        Settings(max_errors=0),
        transport=mock_runtime([decision(), final_message("E999")]),
    ).run("TEST_ONLY")
    assert result["status"] == "failed" and result["final"] is None


@pytest.mark.asyncio
async def test_clarification_without_tools(tools):
    message = {
        "role": "assistant",
        "content": json.dumps(
            {
                "status": "clarification",
                "reason": "missing_geography_or_periods",
                "claims": {},
            }
        ),
    }
    result = await MemoryAgent(tools, transport=mock_runtime([message])).run(
        "Compare complaints"
    )
    assert result["final"]["status"] == "clarification" and result["events"] == []


@pytest.mark.asyncio
async def test_invalid_tool_bounded(tools):
    message = {
        "role": "assistant",
        "tool_calls": [
            {"function": {"name": "execute_sql", "arguments": {"sql": "SELECT 1"}}}
        ],
    }
    result = await MemoryAgent(
        tools,
        Settings(max_errors=0),
        transport=mock_runtime(
            [decision("get_complaint", {"complaint_id": "1"}), message]
        ),
    ).run("TEST_ONLY")
    assert (
        result["status"] == "failed"
        and result["events"][0]["error"]["type"] == "ValueError"
    )


@pytest.mark.asyncio
async def test_truncated_response_never_accepted(tools):
    response = {
        "message": final_message(),
        "done_reason": "length",
        "prompt_eval_count": 100,
        "eval_count": 1500,
    }
    result = await MemoryAgent(tools, transport=mock_runtime([response])).run(
        "TEST_ONLY"
    )
    assert result["status"] == "failed" and result["final"] is None
    assert "truncated" in result["error"]["message"]


@pytest.mark.asyncio
async def test_cancellation_is_checkpointed(tools):
    entered = asyncio.Event()

    async def handle(request):
        if request.url.path == "/api/chat":
            entered.set()
            await asyncio.Event().wait()
        return mock_runtime([]).handle_request(request)

    agent = MemoryAgent(tools, transport=httpx.MockTransport(handle))
    task = asyncio.create_task(agent.run("TEST_ONLY"))
    await entered.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert agent.saved["status"] == "cancelled" and agent.saved["final"] is None


def test_schema_refs_and_numeric_support(tools):
    schema = inline_schema(CompareArgs.model_json_schema())
    assert "$ref" not in json.dumps(schema) and "$defs" not in schema
    assert (
        schema["properties"]["a"]["properties"]["state"]["anyOf"][0]["type"] == "string"
    )
    result = tools.compare_periods(
        CompareArgs(
            a=Filters(start="2025-04-01", end="2025-07-01"),
            b=Filters(start="2025-07-01", end="2025-10-01"),
        )
    )
    registry = {}
    register_evidence(result, registry, "TEST_EVENT")
    final = {
        "status": "completed",
        "answer": "TEST_ONLY",
        "claims": [
            {
                "text": "TEST_ONLY",
                "evidence_ids": ["E1"],
                "quantities": [
                    {"evidence_id": "E1", "field": "denominator.a", "value": 1}
                ],
            }
        ],
    }
    assert (
        validate_final(json.dumps(final), registry).claims[0].quantities[0].value == 1
    )
    final["claims"][0]["quantities"][0]["value"] = 999
    with pytest.raises(ValueError, match="must equal"):
        validate_final(json.dumps(final), registry)
    final["claims"][0]["quantities"][0]["value"] = float("nan")
    with pytest.raises(ValueError):
        validate_final(json.dumps(final), registry)


def test_strict_json():
    with pytest.raises(ValueError):
        strict_loads('{"score":NaN}')


def test_flat_native_adapter_keeps_shared_calculations():
    from ledgerlens.agent.tool_adapter import shared_arguments

    args = shared_arguments(
        "compare_periods", {"state": "CA", "period_a": "2025-Q2", "period_b": "2025-Q3"}
    )
    parsed = CompareArgs.model_validate(args)
    assert parsed.a.state == parsed.b.state == "CA"
    assert parsed.a.end == parsed.b.start
    with pytest.raises(ValueError):
        shared_arguments("aggregate_complaints", {"state": "CA"})


def test_quarter_boundaries_and_supported_report_rendering(tools):
    from ledgerlens.agent.protocol import render_selection
    from ledgerlens.agent.tool_adapter import period_dates
    from ledgerlens.tools.schemas import AggregateArgs

    assert period_dates("2025-Q2") == {"start": "2025-04-01", "end": "2025-07-01"}
    assert period_dates("2024-Q4") == {"start": "2024-10-01", "end": "2025-01-01"}
    assert period_dates("SNAPSHOT") == {"start": "2024-01-01", "end": "2026-01-01"}
    registry = {}
    register_evidence(
        tools.aggregate_complaints(AggregateArgs(filters=Filters(state="CA"))),
        registry,
        "TEST_EVENT",
    )
    selected = {"status": "completed", "reason": "none", "claims": ["count:E1"]}
    final = render_selection(selected, registry)
    assert "CA: 3 distinct complaints" in final.answer
    assert final.claims[0].quantities[0].value == 3
    selected["claims"][0] = "record:E1"
    with pytest.raises(ValueError, match="not supported"):
        render_selection(selected, registry)
    selected["claims"][0] = "count:E999"
    with pytest.raises(ValueError, match="Nonexistent"):
        render_selection(selected, registry)
    with pytest.raises(ValueError, match="require supported"):
        render_selection(
            {"status": "completed", "reason": "none", "claims": []}, registry
        )


def test_capability_gates_do_not_infer_results():
    from ledgerlens.agent.capabilities import initial_capabilities

    assert initial_capabilities("Compare CA Q2 and Q3 2025")["actions"] == [
        "compare_periods"
    ]
    assert initial_capabilities("Compare complaints")["outcome"] == "clarification"
    assert (
        initial_capabilities("Compare national Q1 and Q2 2026")["reason"]
        == "outside_snapshot"
    )
    assert (
        initial_capabilities("Calculate complaints per customer")["reason"]
        == "customer_denominator_unavailable"
    )
    assert initial_capabilities("Count CA complaints in Q2 2025")["actions"] == [
        "aggregate_complaints"
    ]


def test_ballot_contract_and_required_comparison(tools):
    from ledgerlens.agent.protocol import (
        parse_selection,
        selection_schema,
        validate_completion,
    )

    registry = {}
    register_evidence(
        tools.compare_periods(
            CompareArgs(
                a=Filters(start="2025-04-01", end="2025-07-01"),
                b=Filters(start="2025-07-01", end="2025-10-01"),
            )
        ),
        registry,
        "TEST",
    )
    schema = selection_schema(registry)
    ballot = {
        k: k.startswith("issue_change:")
        for k in schema["properties"]["claims"]["properties"]
    }
    selected = parse_selection(
        json.dumps({"status": "completed", "reason": "none", "claims": ballot}),
        registry,
    )
    with pytest.raises(ValueError, match="comparison claim"):
        validate_completion(selected, registry, {"actions": ["compare_periods"]}, False)
    ballot["comparison:E1"] = True
    selected = parse_selection(
        json.dumps({"status": "completed", "reason": "none", "claims": ballot}),
        registry,
    )
    validate_completion(selected, registry, {"actions": ["compare_periods"]}, False)
    ballot["comparison:E1"] = "true"
    with pytest.raises(ValueError, match="booleans"):
        parse_selection(
            json.dumps({"status": "completed", "reason": "none", "claims": ballot}),
            registry,
        )


def test_empty_optional_model_slots_preserve_company():
    from ledgerlens.agent.tool_adapter import shared_arguments

    args = shared_arguments(
        "compare_periods",
        {
            "period_a": "2025-Q2",
            "period_b": "2025-Q3",
            "state": "CA",
            "company": "CITIBANK, N.A.",
            "issue": "",
        },
    )
    assert args["a"]["issue"] is None
    assert args["a"]["company"] == "CITIBANK, N.A."
    with pytest.raises(ValueError, match="overlap"):
        shared_arguments(
            "compare_periods", {"period_a": "2025-Q2", "period_b": "2025-Q2"}
        )


def test_missing_geography_or_year_cannot_be_assumed():
    from ledgerlens.agent.capabilities import initial_capabilities

    for question in [
        "Compare credit-card complaints in Q2 and Q3 2025",
        "Compare CA complaints in Q2 and Q3",
        "How many complaints in Q2 2025?",
        "How many CA complaints?",
    ]:
        assert initial_capabilities(question)["outcome"] == "clarification"
    assert initial_capabilities("Compare California complaints in Q2 and Q3 2025")[
        "actions"
    ] == ["compare_periods"]


def test_no_evidence_contract_cannot_invent_claims():
    from ledgerlens.agent.protocol import parse_selection, selection_schema

    schema = selection_schema({})
    assert schema["properties"]["claims"]["maxItems"] == 0
    assert "claims" in schema["required"]
    for empty in [[], {}]:
        selected = parse_selection(
            json.dumps(
                {
                    "status": "unsupported",
                    "reason": "customer_denominator_unavailable",
                    "claims": empty,
                }
            ),
            {},
        )
        assert selected.claims == []
    with pytest.raises(ValueError):
        parse_selection(
            json.dumps(
                {
                    "status": "unsupported",
                    "reason": "customer_denominator_unavailable",
                    "claims": ["count:E1"],
                }
            ),
            {},
        )


@pytest.mark.asyncio
async def test_tool_failure_reaches_next_model_context(tools, monkeypatch):
    """Synthetic service failure checks context propagation, not model accuracy."""

    def unavailable(*args):
        raise RuntimeError("TEST_ONLY unavailable source")

    monkeypatch.setattr(tools, "dispatch", unavailable)
    responses = [
        decision("get_complaint", {"complaint_id": "1"}),
        {
            "role": "assistant",
            "tool_calls": [
                {
                    "function": {
                        "name": "get_complaint",
                        "arguments": {"complaint_id": "1"},
                    }
                }
            ],
        },
        {
            "role": "assistant",
            "content": json.dumps(
                {
                    "status": "unsupported",
                    "reason": "insufficient_evidence",
                    "claims": {},
                }
            ),
        },
    ]
    transport = mock_runtime(responses)
    requests = []

    async def capture(request):
        if request.url.path == "/api/chat":
            requests.append(json.loads(request.content))
        return await transport.handle_async_request(request)

    result = await MemoryAgent(tools, transport=httpx.MockTransport(capture)).run(
        "Inspect complaint 1"
    )
    assert result["final"]["status"] == "unsupported"
    assert result["events"][0]["error"]["type"] == "RuntimeError"
    final_context = requests[-1]["messages"][-1]["content"]
    assert "TEST_ONLY unavailable source" in final_context
    assert "get_complaint" in final_context
    assert result["evidence"] == {}
