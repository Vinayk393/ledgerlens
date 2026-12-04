"""Bounded native Ollama tools, schema-constrained finalization, durable events.

Qwen3's installed legacy template requires think=True for correctly separated
native tool output. Private reasoning is discarded. Finalization uses a separate
schema-constrained request with think=False; no tool grammar competes with JSON.
"""

import asyncio
import fcntl
import hashlib
import json
import re
import time
import uuid
from datetime import datetime, timezone
from typing import Literal

import httpx
from pydantic import BaseModel, Field
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError

from ledgerlens.agent.capabilities import initial_capabilities
from ledgerlens.agent.input_scope import validate_selected_scope
from ledgerlens.agent.protocol import (
    CATALOG,
    DESCRIPTIONS,
    PROMPT_VERSION,
    SYSTEM,
    Decision,
    Selection,
    inline_schema,
    parse_selection,
    register_evidence,
    render_selection,
    selection_schema,
    strict_loads,
    validate_completion,
)
from ledgerlens.agent.tool_adapter import MODEL_SCHEMAS, native_schema, shared_arguments
from ledgerlens.ingestion.fetch import ROOT
from ledgerlens.repository.models import Investigation, ToolEvent
from ledgerlens.tools.service import Tools


class Settings(BaseModel):
    model: Literal["qwen3:4b", "qwen3:8b"] = "qwen3:4b"
    num_ctx: int = Field(4096, ge=2048, le=8192)
    num_predict: int = Field(1500, ge=100, le=2400)
    temperature: float = Field(0.6, ge=0, le=1)
    top_p: float = Field(0.95, ge=0.01, le=1)
    top_k: int = Field(20, ge=1, le=100)
    seed: int = 42
    max_tool_calls: int = Field(6, ge=1, le=8)
    max_errors: int = Field(2, ge=0, le=3)
    total_timeout: float = Field(360, ge=10, le=600)
    token_budget: int = Field(28000, ge=1000, le=48000)


def atomic_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False))
    temp.replace(path)


class Agent:
    def __init__(
        self,
        tools: Tools,
        settings: Settings | None = None,
        base_url="http://127.0.0.1:11434",
        transport=None,
    ):
        self.tools = tools
        self.settings = settings or Settings()
        self.base_url = base_url
        self.transport = transport

    def save(self, record):
        atomic_json(ROOT / "data/runs" / f"{record['id']}.json", record)
        try:
            with self.tools.engine.begin() as con:
                statement = insert(Investigation).values(
                    id=record["id"],
                    snapshot_id=self.tools.snapshot_id,
                    payload=record,
                )
                con.execute(
                    statement.on_conflict_do_update(
                        index_elements=["id"],
                        set_={"payload": record},
                    )
                )
                for event in record["events"]:
                    con.execute(
                        insert(ToolEvent)
                        .values(
                            id=event["id"],
                            investigation_id=record["id"],
                            payload=event,
                        )
                        .on_conflict_do_nothing()
                    )
        except SQLAlchemyError as exc:
            warning = {
                "type": type(exc).__name__,
                "message": "Database checkpoint unavailable; local JSON checkpoint retained.",
            }
            if warning not in record.setdefault("persistence_warnings", []):
                record["persistence_warnings"].append(warning)
            atomic_json(ROOT / "data/runs" / f"{record['id']}.json", record)

    async def run(self, question: str):
        if not question.strip() or len(question) > 4000:
            raise ValueError("Question must contain 1–4000 characters")
        path = ROOT / "data/agent.lock"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise ValueError(
                    "Another LedgerLens model run is active; run one model at a time."
                ) from exc
            return await self._run(question)

    async def _run(self, question):
        settings = self.settings
        started = time.perf_counter()
        errors = calls = tokens = 0
        evidence, observations = {}, []
        phase = "plan"
        decision = None
        wants_examples = bool(
            re.search(r"example|inspect|supporting.*record", question, re.I)
        )
        capability = initial_capabilities(question)
        next_actions = capability["actions"]
        if next_actions == []:
            phase = "final"
        record = {
            "id": str(uuid.uuid4()),
            "snapshot_id": self.tools.snapshot_id,
            "question": question,
            "status": "running",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "settings": {
                **settings.model_dump(),
                "tool_think": True,
                "final_think": False,
                "tool_selection": "schema-constrained plan, concrete native call",
                "per_tool_limits": {
                    "aggregate_complaints": 1,
                    "compare_periods": 1,
                    "list_complaints": 1,
                    "get_complaint": 2,
                    "search_narratives": 1,
                },
                "final_format": "Boolean evidence ballot converted to Selection",
                "answer_rendering": "application_from_model_selected_evidence",
            },
            "prompt_version": PROMPT_VERSION,
            "prompt_sha256": hashlib.sha256((SYSTEM + CATALOG).encode()).hexdigest(),
            "events": [],
            "model_requests": [],
            "evidence": {},
            "capability_check": capability,
            "review_status": "unreviewed",
            "final": None,
        }
        base_messages = [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": question},
        ]
        messages = [
            {
                "role": "system",
                "content": SYSTEM.split("Keep the final answer concise")[0],
            },
            {"role": "user", "content": question + "\n/no_think"},
        ]
        native = [
            {
                "type": "function",
                "function": {
                    "name": name,
                    "description": DESCRIPTIONS[name],
                    "parameters": native_schema(schema.model_json_schema()),
                },
            }
            for name, schema in MODEL_SCHEMAS.items()
        ]

        async with httpx.AsyncClient(
            base_url=self.base_url,
            timeout=settings.total_timeout,
            transport=self.transport,
        ) as client:
            try:
                async with asyncio.timeout(settings.total_timeout):
                    tags = (await self._request(client, "GET", "/api/tags"))["models"]
                    tag = next((m for m in tags if m["name"] == settings.model), None)
                    if tag is None:
                        raise ValueError(f"Model {settings.model} is not installed")
                    loaded = (await self._request(client, "GET", "/api/ps"))["models"]
                    if any(m["name"] != settings.model for m in loaded):
                        raise ValueError(
                            "Another Ollama model is loaded; unload it before this run"
                        )
                    show = await self._request(
                        client, "POST", "/api/show", {"model": settings.model}
                    )
                    record["provenance"] = {
                        "model": tag,
                        "runtime": await self._request(client, "GET", "/api/version"),
                        "model_details": show.get("details"),
                        "prompt": {"system": SYSTEM, "catalog": CATALOG},
                        "capabilities": show.get("capabilities"),
                        "native_schema_sha256": hashlib.sha256(
                            json.dumps(native, sort_keys=True).encode()
                        ).hexdigest(),
                        "template_sha256": hashlib.sha256(
                            show.get("template", "").encode()
                        ).hexdigest(),
                        "model_parameters": show.get("parameters"),
                        "selection_contract_sha256": hashlib.sha256(
                            json.dumps(
                                Selection.model_json_schema(), sort_keys=True
                            ).encode()
                        ).hexdigest(),
                    }
                    self.save(record)
                    for _ in range(
                        settings.max_tool_calls * 2 + settings.max_errors + 6
                    ):
                        remaining = settings.token_budget - tokens - settings.num_ctx
                        if remaining < 100:
                            raise ValueError("Measured token budget exhausted")
                        if phase == "plan":
                            messages = [
                                *base_messages,
                                {
                                    "role": "user",
                                    "content": CATALOG
                                    + "\nACTUAL OBSERVATIONS:\n"
                                    + json.dumps(
                                        observations,
                                        ensure_ascii=False,
                                        allow_nan=False,
                                    ),
                                },
                            ]
                        if phase == "tools":
                            messages = [
                                {
                                    "role": "system",
                                    "content": "Execute the specified native function call using the provided arguments exactly. The arguments have been validated. Do not calculate or answer the research question.",
                                },
                                {
                                    "role": "user",
                                    "content": f"Call {decision.action} with these exact arguments: "
                                    + json.dumps(decision.arguments, allow_nan=False),
                                },
                            ]
                        if phase == "final":
                            # Fresh bounded context excludes raw assistant prose and all private reasoning.
                            messages = [
                                *base_messages,
                                {
                                    "role": "user",
                                    "content": "Select qualified claim codes (kind:Ehandle) for the question using ONLY these actual observations. "
                                    "Use count for aggregate summaries; comparison for comparison totals; issue_change for individual comparison rows; record only for get_complaint rows; narrative_unavailable for search_narratives. "
                                    "Use completed/none for supported reports. Otherwise choose clarification/missing_geography_or_periods or unsupported with the appropriate reason. "
                                    "Set each available claim code to true or false. Select the total comparison/count AND relevant issue changes AND inspected examples when requested. No prose or invented quantities.\n"
                                    + json.dumps(
                                        observations,
                                        ensure_ascii=False,
                                        allow_nan=False,
                                    ),
                                },
                            ]
                        body = {
                            "model": settings.model,
                            "messages": messages,
                            "stream": False,
                            "think": phase == "tools",
                            "keep_alive": "2m",
                            "options": {
                                "num_ctx": settings.num_ctx,
                                "num_predict": min(settings.num_predict, remaining),
                                "temperature": settings.temperature,
                                "top_p": settings.top_p,
                                "top_k": settings.top_k,
                                "seed": settings.seed,
                            },
                        }
                        if phase == "tools":
                            # A concrete primitive signature avoids the installed renderer's
                            # ambiguous optional/union schema presentation. Pydantic still
                            # validates the complete arguments before any shared tool executes.
                            properties = {
                                key: {
                                    "type": "integer"
                                    if isinstance(value, int)
                                    else "string"
                                }
                                for key, value in decision.arguments.items()
                            }
                            body["tools"] = [
                                {
                                    "type": "function",
                                    "function": {
                                        "name": decision.action,
                                        "description": DESCRIPTIONS[decision.action],
                                        "parameters": {
                                            "type": "object",
                                            "properties": properties,
                                            "required": list(properties),
                                        },
                                    },
                                }
                            ]
                        elif phase == "plan":
                            decision_schema = inline_schema(
                                Decision.model_json_schema()
                            )
                            limits = record["settings"]["per_tool_limits"]
                            available = [
                                name
                                for name in MODEL_SCHEMAS
                                if sum(e["name"] == name for e in record["events"])
                                < limits[name]
                                and (next_actions is None or name in next_actions)
                            ]
                            decision_schema["properties"]["action"]["enum"] = (
                                available
                                if next_actions is not None and available
                                else [*available, "finish"]
                            )
                            if available == ["get_complaint"]:
                                known = {
                                    str(row["complaint_id"])
                                    for obs in observations
                                    for row in obs.get("rows", [])
                                    if "complaint_id" in row
                                }
                                inspected = {
                                    e["arguments"].get("complaint_id")
                                    for e in record["events"]
                                    if e["name"] == "get_complaint" and not e["error"]
                                }
                                remaining_ids = sorted(known - inspected)
                                if remaining_ids:
                                    decision_schema["properties"]["arguments"] = {
                                        "type": "object",
                                        "properties": {
                                            "complaint_id": {
                                                "type": "string",
                                                "enum": remaining_ids,
                                            }
                                        },
                                        "required": ["complaint_id"],
                                        "additionalProperties": False,
                                    }
                            body["format"] = decision_schema
                        else:
                            final_schema = selection_schema(evidence)
                            if capability["outcome"]:
                                final_schema["properties"]["status"]["enum"] = [
                                    capability["outcome"]
                                ]
                                final_schema["properties"]["reason"]["enum"] = [
                                    capability["reason"]
                                ]
                            body["format"] = final_schema
                        # Conservative guard including schemas, before runtime truncation can occur.
                        prompt_chars = len(
                            json.dumps(messages, ensure_ascii=False)
                        ) + len(json.dumps(body.get("tools", [])))
                        if prompt_chars > settings.num_ctx * 4:
                            if phase == "tools" and observations:
                                phase = "final"
                                continue
                            raise ValueError(
                                "Bounded context is full; narrow the question"
                            )
                        t = time.perf_counter()
                        response = await self._request(
                            client, "POST", "/api/chat", body
                        )
                        prompt_tokens = response.get("prompt_eval_count")
                        generated_tokens = response.get("eval_count")
                        if not isinstance(prompt_tokens, int) or not isinstance(
                            generated_tokens, int
                        ):
                            raise ValueError(
                                "Runtime did not return measured token usage"
                            )
                        tokens += prompt_tokens + generated_tokens
                        telemetry = {
                            "request_sha256": hashlib.sha256(
                                json.dumps(
                                    body, sort_keys=True, ensure_ascii=False
                                ).encode()
                            ).hexdigest(),
                            "requested_num_predict": body["options"]["num_predict"],
                            "think": body["think"],
                            "phase": phase,
                            "duration_ms": round((time.perf_counter() - t) * 1000, 2),
                            "prompt_tokens": prompt_tokens,
                            "generated_tokens": generated_tokens,
                            "done_reason": response.get("done_reason"),
                            "private_thinking_discarded": bool(
                                response["message"].get("thinking")
                            ),
                        }
                        record["model_requests"].append(telemetry)
                        record["memory"] = await self._request(client, "GET", "/api/ps")
                        message = response["message"]
                        self.save(record)
                        if tokens > settings.token_budget:
                            raise ValueError("Measured token budget exceeded")
                        if response.get("done_reason") == "length":
                            raise ValueError(
                                "Model output truncated at generation budget; no answer accepted"
                            )
                        if phase == "plan":
                            try:
                                decision = Decision.model_validate(
                                    strict_loads(message.get("content", ""))
                                )
                                if decision.action == "finish":
                                    # A finish action has no tool arguments. Discard arbitrary intermediate prose.
                                    decision.arguments = {}
                                telemetry["selection"] = decision.model_dump()
                                if decision.action == "finish":
                                    phase = "final"
                                elif calls >= settings.max_tool_calls:
                                    phase = "final"
                                else:
                                    if decision.action not in available:
                                        raise ValueError(
                                            "Per-tool budget exhausted; choose an available tool or finish"
                                        )
                                    decision.arguments = (
                                        MODEL_SCHEMAS[decision.action]
                                        .model_validate(decision.arguments)
                                        .model_dump(
                                            mode="json",
                                            exclude_none=True,
                                            exclude_unset=True,
                                        )
                                    )
                                    decision.arguments.pop("product", None)
                                    shared_arguments(
                                        decision.action, decision.arguments
                                    )
                                    validate_selected_scope(
                                        question, decision.action, decision.arguments
                                    )
                                    if any(
                                        e["name"] == decision.action
                                        and e["arguments"] == decision.arguments
                                        and not e["error"]
                                        for e in record["events"]
                                    ):
                                        raise ValueError(
                                            "Duplicate completed call; choose another tool or finish"
                                        )
                                    phase = "tools"
                            except (ValueError, TypeError) as exc:
                                errors += 1
                                telemetry["validation_error"] = str(exc)[:500]
                                observations.append(
                                    {"argument_validation_error": str(exc)[:300]}
                                )
                                if errors > settings.max_errors:
                                    raise ValueError(
                                        "Decision validation budget exhausted"
                                    ) from exc
                            self.save(record)
                            continue
                        if phase == "tools" and message.get("tool_calls"):
                            # The assistant tool-call message contains no content or thinking fields.
                            tool_calls = message["tool_calls"]
                            if len(tool_calls) != 1:
                                raise ValueError(
                                    "Expected exactly the selected native call"
                                )
                            if len(tool_calls) > settings.max_tool_calls - calls:
                                raise ValueError(
                                    "Parallel tool-call batch exceeds remaining budget"
                                )
                            messages.append(
                                {
                                    "role": "assistant",
                                    "content": "",
                                    "tool_calls": tool_calls,
                                }
                            )
                            for call in tool_calls:
                                calls += 1
                                fn = call.get("function", {})
                                name, args = fn.get("name", ""), fn.get("arguments", {})
                                event_id = str(uuid.uuid4())
                                t = time.perf_counter()
                                error = None
                                try:
                                    if (
                                        name != decision.action
                                        or args != decision.arguments
                                    ):
                                        raise ValueError(
                                            "Native call differs from the validated selected action/arguments"
                                        )
                                    if name == "get_complaint":
                                        known = {
                                            str(row["complaint_id"])
                                            for obs in observations
                                            for row in obs.get("rows", [])
                                            if "complaint_id" in row
                                        }
                                        known.update(
                                            re.findall(r"\b\d{6,12}\b", question)
                                        )
                                        known.update(
                                            re.findall(
                                                r"complaint\s+(\d{1,12})\b",
                                                question,
                                                re.I,
                                            )
                                        )
                                        if args.get("complaint_id") not in known:
                                            raise ValueError(
                                                "Record ID must come from source discovery or the explicit question"
                                            )
                                    normalized_args = shared_arguments(name, args)
                                    result = await asyncio.to_thread(
                                        self.tools.dispatch, name, normalized_args
                                    )
                                    compact = register_evidence(
                                        result, evidence, event_id
                                    )
                                except Exception as exc:
                                    errors += 1
                                    error = {
                                        "type": type(exc).__name__,
                                        "message": str(exc)[:500],
                                    }
                                    result = compact = {"tool": name, "error": error}
                                # Keep failures in the next bounded model context as well as the trace.
                                observations.append(compact)
                                record["events"].append(
                                    {
                                        "id": event_id,
                                        "name": name,
                                        "arguments": args,
                                        "result": result,
                                        "duration_ms": round(
                                            (time.perf_counter() - t) * 1000, 2
                                        ),
                                        "error": error,
                                    }
                                )
                                record["evidence"] = evidence
                                self.save(record)
                                messages.append(
                                    {
                                        "role": "tool",
                                        "tool_name": name,
                                        "content": json.dumps(compact, allow_nan=False),
                                    }
                                )
                                if errors > settings.max_errors:
                                    raise ValueError(
                                        "Invalid-call/error budget exhausted"
                                    )
                            if (
                                name in ("aggregate_complaints", "compare_periods")
                                and wants_examples
                                and not error
                            ):
                                next_actions = {"list_complaints"}
                                phase = "plan"
                            elif (
                                name == "list_complaints"
                                and result.get("rows")
                                and not error
                            ):
                                next_actions = {"get_complaint"}
                                phase = "plan"
                            elif (
                                name == "get_complaint"
                                and wants_examples
                                and not error
                                and sum(
                                    e["name"] == "get_complaint"
                                    for e in record["events"]
                                )
                                < 2
                                and any(
                                    str(row.get("complaint_id"))
                                    not in {
                                        e["arguments"].get("complaint_id")
                                        for e in record["events"]
                                        if e["name"] == "get_complaint"
                                    }
                                    for obs in observations
                                    for row in obs.get("rows", [])
                                    if "complaint_id" in row
                                )
                            ):
                                next_actions = {"get_complaint"}
                                phase = "plan"
                            else:
                                phase = "final"
                            continue
                        if phase == "tools":
                            # Do not parse or persist unstructured prose as a result or reasoning trace.
                            phase = "final"
                            continue
                        try:
                            selected = parse_selection(
                                message.get("content", ""), evidence
                            )
                            validate_completion(
                                selected, evidence, capability, wants_examples
                            )
                            final = render_selection(selected, evidence)
                            record["model_ballot"] = strict_loads(
                                message.get("content", "")
                            )
                            record["model_final"] = selected.model_dump()
                            record["final"] = final.model_dump()
                            record["status"] = "completed"
                            break
                        except (ValueError, TypeError) as exc:
                            errors += 1
                            telemetry["validation_error"] = str(exc)[:500]
                            self.save(record)
                            if errors > settings.max_errors:
                                raise ValueError(
                                    "Final-response validation budget exhausted"
                                ) from exc
                            # Retry schema-constrained finalization with the concrete validation error.
                            observations.append({"validation_error": str(exc)[:300]})
                    else:
                        raise ValueError("Round budget exhausted")
            except asyncio.CancelledError:
                record["status"] = "cancelled"
                record["error"] = {
                    "type": "CancelledError",
                    "message": "Caller cancelled; HTTP request closed. Server-side GPU cancellation is runtime dependent.",
                }
                raise
            except Exception as exc:
                record["status"] = "failed"
                record["error"] = {
                    "type": type(exc).__name__,
                    "message": str(exc)[:1000],
                }
            finally:
                record["elapsed_ms"] = round((time.perf_counter() - started) * 1000, 2)
                record["token_usage"] = tokens
                record["invalid_calls_or_outputs"] = errors
                self.save(record)
        return record

    @staticmethod
    async def _request(client, method, path, body=None):
        response = await client.request(method, path, json=body)
        response.raise_for_status()
        return response.json()
