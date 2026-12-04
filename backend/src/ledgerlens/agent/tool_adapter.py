"""Model-friendly period labels mapped to existing typed analytical functions."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from ledgerlens.tools.schemas import CompareArgs, Filters

Period = Literal[
    "2024-Q1",
    "2024-Q2",
    "2024-Q3",
    "2024-Q4",
    "2025-Q1",
    "2025-Q2",
    "2025-Q3",
    "2025-Q4",
    "SNAPSHOT",
]


def period_dates(period):
    if period == "SNAPSHOT":
        return {"start": "2024-01-01", "end": "2026-01-01"}
    year, quarter = map(int, period.replace("-Q", "-").split("-"))
    return {
        "start": date(year, (quarter - 1) * 3 + 1, 1).isoformat(),
        "end": date(year + 1, 1, 1).isoformat()
        if quarter == 4
        else date(year, quarter * 3 + 1, 1).isoformat(),
    }


class Dimensions(BaseModel):
    model_config = ConfigDict(extra="forbid")
    product: Literal["Credit card"] = "Credit card"
    state: str | None = None
    company: str | None = None
    issue: str | None = None

    @field_validator("state", "company", "issue", mode="before")
    @classmethod
    def empty_optional_dimension(cls, value):
        # Empty model slots mean no filter. Nonempty original labels are preserved.
        return None if isinstance(value, str) and not value.strip() else value


class Window(Dimensions):
    period: Period | None = None
    start: date | None = None
    end: date | None = None

    @model_validator(mode="after")
    def window(self):
        if self.period:
            if self.start or self.end:
                raise ValueError("Use period OR explicit start/end, not both")
        elif not (self.start and self.end):
            raise ValueError("Supply period such as 2025-Q2, or both start/end")
        return self


class Aggregate(Window):
    group_by: Literal["state", "issue", "company", "month"] = "state"
    limit: int = Field(5, ge=1, le=100)


class Compare(Dimensions):
    period_a: Period
    period_b: Period


class ListRecords(Window):
    limit: int = Field(2, ge=1, le=10)


class Narrative(Window):
    query: str = Field(min_length=1, max_length=200)


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid")
    complaint_id: str = Field(pattern=r"^\d{1,12}$")


MODEL_SCHEMAS = {
    "aggregate_complaints": Aggregate,
    "compare_periods": Compare,
    "list_complaints": ListRecords,
    "get_complaint": Record,
    "search_narratives": Narrative,
}


def shared_arguments(name, arguments):
    if name not in MODEL_SCHEMAS:
        raise ValueError("Unknown analytical tool")
    args = (
        MODEL_SCHEMAS[name]
        .model_validate(arguments)
        .model_dump(mode="json", exclude_none=True)
    )
    if name == "get_complaint":
        return args
    dimensions = {k: args[k] for k in ("state", "company", "issue") if k in args}
    if name == "compare_periods":
        return CompareArgs(
            a=Filters(**period_dates(args["period_a"]), **dimensions),
            b=Filters(**period_dates(args["period_b"]), **dimensions),
        ).model_dump(mode="json")
    window = (
        period_dates(args["period"])
        if args.get("period")
        else {"start": args["start"], "end": args["end"]}
    )
    filters = Filters(**window, **dimensions).model_dump(mode="json")
    return {
        "filters": filters,
        **{k: args[k] for k in ("group_by", "limit", "query") if k in args},
    }


def native_schema(schema):
    from ledgerlens.agent.protocol import inline_schema

    result = inline_schema(schema)
    for value in result.get("properties", {}).values():
        if "anyOf" in value:
            value.update(
                next(
                    branch
                    for branch in value.pop("anyOf")
                    if branch.get("type") != "null"
                )
            )
        value.pop("default", None)
    return result
