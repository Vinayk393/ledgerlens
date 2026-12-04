from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Filters(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    start: date = date(2024, 1, 1)
    end: date = date(2026, 1, 1)
    state: str | None = Field(
        None,
        min_length=2,
        max_length=80,
        description="Exact state code; MISSING selects missing geography",
    )
    company: str | None = Field(None, min_length=1, max_length=300)
    issue: str | None = Field(None, min_length=1, max_length=300)

    @model_validator(mode="after")
    def dates(self):
        if not date(2024, 1, 1) <= self.start < self.end <= date(2026, 1, 1):
            raise ValueError(
                "Dates must be ordered inside [2024-01-01, 2026-01-01); end is exclusive"
            )
        if self.state:
            self.state = self.state.upper()
        return self


class AggregateArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    filters: Filters = Field(default_factory=Filters)
    group_by: Literal["issue", "company", "state", "month"] = "issue"
    limit: int = Field(50, ge=1, le=100)


class CompareArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    a: Filters
    b: Filters

    @model_validator(mode="after")
    def compatible(self):
        for k in ("state", "company", "issue"):
            if getattr(self.a, k) != getattr(self.b, k):
                raise ValueError(f"Comparison requires matching {k} filters")
        if not (self.a.end <= self.b.start or self.b.end <= self.a.start):
            raise ValueError("Comparison periods must not overlap")
        return self


class SearchArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    filters: Filters = Field(default_factory=Filters)
    query: str = Field(min_length=1, max_length=200)
    limit: int = Field(10, ge=1, le=25)


class GetArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    complaint_id: str = Field(pattern=r"^\d{1,12}$")


class ListArgs(BaseModel):
    """Bounded source-record discovery, distinct from unavailable narrative search."""

    model_config = ConfigDict(extra="forbid")
    filters: Filters = Field(default_factory=Filters)
    limit: int = Field(3, ge=1, le=10)
