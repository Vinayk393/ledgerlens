import os

import pytest
from fastapi.testclient import TestClient

from ledgerlens.api.app import app

client = TestClient(app)


def test_v1_rejects_extra_fields_with_structured_422():
    res = client.post(
        "/v1/complaints/query",
        json={"limit": 5, "unknown_field": "nope"},
        headers={"X-Request-ID": "req-extra-1"},
    )
    assert res.status_code == 422
    assert res.headers.get("X-Request-ID") == "req-extra-1"
    body = res.json()
    assert body["error"]["code"] == "validation_error"
    assert body["error"]["type"] == "RequestValidationError"
    assert body["error"]["request_id"] == "req-extra-1"
    assert isinstance(body["error"]["details"], list)


def test_v1_complaint_id_path_validation():
    res = client.get("/v1/complaints/not-a-number")
    assert res.status_code == 422
    body = res.json()
    assert body["error"]["code"] == "validation_error"
    assert body["error"]["request_id"]


@pytest.mark.skipif(
    os.getenv("LEDGERLENS_INTEGRATION") != "1",
    reason="Set LEDGERLENS_INTEGRATION=1 to run PostgreSQL v1 API tests",
)
def test_v1_health_and_cursor_pagination():
    health = client.get("/v1/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["api_version"] == "v1"

    page1 = client.get("/v1/complaints", params={"state": "CA", "limit": 5})
    assert page1.status_code == 200
    p1 = page1.json()
    assert len(p1["items"]) == 5
    assert p1["has_more"] is True
    assert p1["next_cursor"]

    page2 = client.post(
        "/v1/complaints/query",
        json={"filters": {"state": "CA"}, "cursor": p1["next_cursor"], "limit": 5},
    )
    assert page2.status_code == 200
    p2 = page2.json()
    assert len(p2["items"]) == 5

    ids1 = {item["complaint_id"] for item in p1["items"]}
    ids2 = {item["complaint_id"] for item in p2["items"]}
    assert ids1.isdisjoint(ids2)

    keys1 = [(i["date_received"], i["complaint_id"]) for i in p1["items"]]
    keys2 = [(i["date_received"], i["complaint_id"]) for i in p2["items"]]
    assert keys1 == sorted(keys1)
    assert keys2 == sorted(keys2)
    assert keys1[-1] < keys2[0]


@pytest.mark.skipif(
    os.getenv("LEDGERLENS_INTEGRATION") != "1",
    reason="Set LEDGERLENS_INTEGRATION=1 to run PostgreSQL v1 API tests",
)
def test_v1_invalid_cursor_and_not_found():
    bad_cursor = client.get("/v1/complaints", params={"cursor": "not-base64!!!"})
    assert bad_cursor.status_code == 422
    assert bad_cursor.json()["error"]["code"] == "unprocessable_entity"

    missing = client.get("/v1/complaints/999999999999")
    assert missing.status_code == 404
    body = missing.json()
    assert body["error"]["code"] == "not_found"
    assert body["error"]["request_id"]
