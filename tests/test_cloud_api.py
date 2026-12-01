"""Unit tests for the cloud API, run against a temporary SQLite database."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

CLOUD_API = Path(__file__).resolve().parents[1] / "cloud_api"
API_KEY = "test-key"

PAYLOAD = {
    "device_id": "edge-node-01",
    "timestamp": "2026-05-06T10:00:00Z",
    "temperature": 25.5,
    "humidity": 60.0,
    "pressure": 1013.0,
    "acceleration": {"x": 0.1, "y": -0.02, "z": 9.81},
    "gyroscope": {"x": 0.001, "y": 0.001, "z": -0.001},
    "voltage": 3.3,
    "current": 0.5,
    "gps": {"lat": 35.5765, "lon": -5.3682},
}


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("API_KEY", API_KEY)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'test.db'}")
    monkeypatch.syspath_prepend(str(CLOUD_API))
    for name in ("main", "models", "database"):
        sys.modules.pop(name, None)
    main = importlib.import_module("main")
    return TestClient(main.app)


def auth(key: str = API_KEY) -> dict[str, str]:
    return {"x-api-key": key}


def test_health_needs_no_key(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_post_then_get_round_trip(client):
    r = client.post("/data", json=PAYLOAD, headers=auth())
    assert r.status_code == 201
    body = r.json()
    assert body["id"] == 1 and body["gps"] == PAYLOAD["gps"]

    rows = client.get("/data", headers=auth()).json()
    assert len(rows) == 1 and rows[0]["acceleration"] == PAYLOAD["acceleration"]


def test_wrong_or_missing_key_is_rejected(client):
    assert client.post("/data", json=PAYLOAD, headers=auth("wrong")).status_code == 401
    assert client.get("/data").status_code == 422  # header required


def test_invalid_payload_is_rejected(client):
    bad = {**PAYLOAD, "temperature": "hot"}
    assert client.post("/data", json=bad, headers=auth()).status_code == 422


def test_filters_by_device_and_limit_and_orders_newest_first(client):
    for i, dev in enumerate(["a", "b", "a"]):
        client.post(
            "/data",
            json={**PAYLOAD, "device_id": dev, "timestamp": f"2026-05-06T10:0{i}:00Z"},
            headers=auth(),
        )
    only_a = client.get("/data?device_id=a", headers=auth()).json()
    assert [r["device_id"] for r in only_a] == ["a", "a"]
    assert only_a[0]["timestamp"] > only_a[1]["timestamp"]
    assert len(client.get("/data?limit=1", headers=auth()).json()) == 1


def test_since_filter(client):
    for minute in (0, 5):
        client.post(
            "/data", json={**PAYLOAD, "timestamp": f"2026-05-06T10:0{minute}:00Z"}, headers=auth()
        )
    rows = client.get("/data?since=2026-05-06T10:03:00", headers=auth()).json()
    assert len(rows) == 1


def test_api_refuses_to_start_without_key(monkeypatch, tmp_path):
    monkeypatch.delenv("API_KEY", raising=False)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'x.db'}")
    monkeypatch.syspath_prepend(str(CLOUD_API))
    for name in ("main", "models", "database"):
        sys.modules.pop(name, None)
    with pytest.raises(RuntimeError):
        importlib.import_module("main")
