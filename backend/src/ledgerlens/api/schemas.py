"""Strict Pydantic v2 request/response and error schemas for /v1/ endpoints."""

from __future__ import annotations

import base64
import json
from datetime import date
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from ledgerlens.agent.input_scope import validate_question_scope
from ledgerlens.tools.schemas import Filters


class ApiErrorDetail(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str
    type: str
    message: str
    request_id: str | None = None
    details: Any = None


class ApiErrorResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    detail: Any
    error: ApiErrorDetail


class HealthV1Response(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: str
    api_version: str = "v1"
    snapshot_id: str


class ComplaintItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    snapshot_id: str
    complaint_id: str
    date_received: date
    product: str
    sub_product: str | None = None
    issue: str
    sub_issue: str | None = None
    company: str
    state: str | None = None
    company_response: str | None = None
    timely: str | None = None
    submitted_via: str | None = None


class ComplaintCursorQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")
    filters: Filters = Field(default_factory=Filters)
    cursor: str | None = Field(None, max_length=256)
    limit: int = Field(25, ge=1, le=100)


class ComplaintPageResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    snapshot_id: str
    items: list[ComplaintItem]
    limit: int
    has_more: bool
    next_cursor: str | None = None


class QuestionV1(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=4000)
    model: str = Field(default="qwen3:4b", min_length=1, max_length=120)

    @field_validator("question")
    @classmethod
    def supported_scope(cls, value: str) -> str:
        return validate_question_scope(value)


def encode_cursor(date_received: date, complaint_id: str) -> str:
    payload = json.dumps(
        {"d": date_received.isoformat(), "id": complaint_id},
        separators=(",", ":"),
    ).encode()
    return base64.urlsafe_b64encode(payload).decode("ascii")


def decode_cursor(cursor: str) -> tuple[date, str]:
    try:
        raw = base64.urlsafe_b64decode(cursor.encode("ascii"))
        data = json.loads(raw)
        if not isinstance(data, dict) or set(data) != {"d", "id"}:
            raise ValueError("Malformed cursor payload")
        return date.fromisoformat(data["d"]), str(data["id"])
    except Exception as exc:
        raise ValueError("Invalid pagination cursor") from exc
