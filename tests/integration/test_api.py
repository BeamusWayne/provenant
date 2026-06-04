"""HTTP surface: start -> view -> approve, receipt detail, clarify, and SSE."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from provenant.api.app import create_app
from provenant.api.deps import get_runtime
from provenant.api.sse import stream_audit
from provenant.config import DBSettings, Settings
from provenant.extract.synthetic import bench_suite
from provenant.runtime import Runtime, build_runtime

pytestmark = pytest.mark.integration


@pytest.fixture
def env(tmp_path) -> Iterator[tuple[TestClient, Runtime]]:  # type: ignore[no-untyped-def]
    settings = Settings(db=DBSettings(url=f"sqlite:///{tmp_path}/t.db"))
    runtime = build_runtime(settings)
    app = create_app()
    app.dependency_overrides[get_runtime] = lambda: runtime
    with TestClient(app) as client:
        yield client, runtime
    app.dependency_overrides.clear()


def test_healthz(env: tuple[TestClient, Runtime]) -> None:
    client, _ = env
    resp = client.get("/api/healthz")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_demo_bill_endpoint(env: tuple[TestClient, Runtime]) -> None:
    client, _ = env
    body = client.get("/api/demo-bill").json()
    assert body["expected_overcharge"] == "233.00"
    assert body["has_prompt_injection"] is True
    assert len(body["upload"]["lines"]) >= 5


def test_full_audit_flow_and_receipt(env: tuple[TestClient, Runtime]) -> None:
    client, _ = env
    start = client.post("/api/audits/start", json={"use_demo": True})
    assert start.status_code == 200
    thread_id = start.json()["thread_id"]
    assert start.json()["status"] == "awaiting_approval"

    view = client.get(f"/api/audits/{thread_id}").json()
    assert view["total_overcharge"]["status"] == "verified"
    assert view["total_overcharge"]["value"] == "233.00"
    assert view["pending"]["kind"] == "approval"
    assert any(f["type"] == "unbundling_violation" for f in view["findings"])
    # A reliability beat must be visible: injection was blocked.
    assert any(e["kind"] == "blocked" for e in view["timeline"])

    receipt_id = view["total_overcharge"]["receipt_id"]
    receipt = client.get(f"/api/audits/{thread_id}/receipts/{receipt_id}").json()
    assert receipt["verified"] is True
    assert receipt["output"] == "233.00"

    approve = client.post(f"/api/audits/{thread_id}/approve", json={"approved": True})
    assert approve.json()["status"] == "completed"


def test_clarify_flow(env: tuple[TestClient, Runtime]) -> None:
    client, _ = env
    garble = next(c for c in bench_suite() if c.name == "clarify_garble")
    start = client.post("/api/audits/start", json={"upload": garble.upload})
    thread_id = start.json()["thread_id"]
    assert start.json()["status"] == "awaiting_clarification"

    view = client.get(f"/api/audits/{thread_id}").json()
    assert view["pending"]["clarify"]["span_id"] == "line:5:qty"

    resumed = client.post(f"/api/audits/{thread_id}/clarify", json={"value": "2"})
    assert resumed.json()["status"] == "awaiting_approval"


def test_unknown_thread_is_404(env: tuple[TestClient, Runtime]) -> None:
    client, _ = env
    assert client.get("/api/audits/does-not-exist").status_code == 404


async def test_sse_stream_yields_timeline_and_state(env: tuple[TestClient, Runtime]) -> None:
    client, runtime = env
    thread_id = client.post("/api/audits/start", json={"use_demo": True}).json()["thread_id"]
    events = [e async for e in stream_audit(runtime, thread_id, delay_s=0)]
    kinds = [e["event"] for e in events]
    assert "timeline" in kinds
    assert kinds[-2:] == ["state", "done"]
