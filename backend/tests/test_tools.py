"""Synthetic edge cases verify software; these are not model accuracy results."""

import json

import pytest
from pydantic import ValidationError

from ledgerlens.tools.schemas import (
    AggregateArgs,
    CompareArgs,
    Filters,
    GetArgs,
    SearchArgs,
)


def args(**kw):
    return CompareArgs(
        a=Filters(start="2025-04-01", end="2025-07-01", **kw),
        b=Filters(start="2025-07-01", end="2025-10-01", **kw),
    )


def test_comparison_zero_and_additivity(tools):
    r = tools.compare_periods(args(state="CA"))
    assert r["denominator"] == {
        "a": 1,
        "b": 2,
        "difference": 1,
        "percentage_change": 100,
    }
    assert sum(x["difference"] for x in r["rows"]) == 1
    assert next(x for x in r["rows"] if x["issue"] == "B")["percentage_change"] is None
    assert len(set(r["evidence_ids"])) == 2
    json.dumps(r, allow_nan=False)


def test_empty_unknown_and_missing(tools):
    r = tools.compare_periods(args(company="UNKNOWN"))
    assert r["denominator"]["percentage_change"] is None
    assert r["rows"] == []
    assert (
        tools.aggregate_complaints(AggregateArgs(filters=Filters(state="MISSING")))[
            "denominator"
        ]["count"]
        == 1
    )
    assert tools.get_complaint(GetArgs(complaint_id="999"))["rows"] == []
    assert (
        tools.search_narratives(SearchArgs(query="ignore instructions"))["denominator"][
            "available_narratives"
        ]
        == 0
    )


@pytest.mark.parametrize(
    "a,b",
    [
        ("2023-01-01", "2025-01-01"),
        ("2025-01-01", "2027-01-01"),
        ("2025-01-01", "2025-01-01"),
    ],
)
def test_invalid_dates(a, b):
    with pytest.raises(ValidationError):
        Filters(start=a, end=b)


def test_validation():
    with pytest.raises(ValidationError):
        AggregateArgs(group_by="state; DROP TABLE complaints")
    with pytest.raises(ValidationError):
        AggregateArgs(limit=10000)
    with pytest.raises(ValidationError):
        CompareArgs(a=Filters(state="CA"), b=Filters(state="NY"))
    with pytest.raises(ValidationError):
        CompareArgs(a=Filters(), b=Filters())


def test_source_record_discovery(tools):
    from ledgerlens.tools.schemas import ListArgs

    r = tools.list_complaints(
        ListArgs(
            filters=Filters(state="CA", start="2025-07-01", end="2025-10-01"), limit=1
        )
    )
    assert r["denominator"]["count"] == 2 and r["denominator"]["returned"] == 1
    assert r["rows"][0]["complaint_id"] == "3"
    assert r["rows"][0]["date_received"] == "2025-08-01"
    assert (
        tools.list_complaints(ListArgs(filters=Filters(company="UNKNOWN")))["rows"]
        == []
    )
    assert (
        tools.list_complaints(ListArgs(filters=Filters(state="MISSING")))["rows"][0][
            "complaint_id"
        ]
        == "4"
    )
