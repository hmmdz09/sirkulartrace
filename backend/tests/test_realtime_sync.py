"""Automated verification for cross-POV real-time SSE and event bus propagation."""

import asyncio
import json
import pytest
import httpx
from app.services.event_bus import event_broker


@pytest.mark.asyncio
async def test_cross_pov_realtime_event_propagation(async_client: httpx.AsyncClient):
    # 1. Baseline event revision
    init_resp = await async_client.get("/api/events/recent?since_id=0")
    assert init_resp.status_code == 200
    base_rev = init_resp.json()["revision"]

    # 2. Verify SSE stream emits a valid initial 'connected' handshake frame
    snap_resp = await async_client.get("/api/events/stream?snapshot=true")
    assert snap_resp.status_code == 200
    assert "text/event-stream" in snap_resp.headers.get("content-type", "")
    lines = [line for line in snap_resp.text.splitlines() if line.strip()]
    assert any(line == "event: connected" for line in lines)
    data_line = next(line for line in lines if line.startswith("data: "))
    connected_payload = json.loads(data_line.split("data: ", 1)[1])
    assert connected_payload["status"] == "live"

    # 3. Waste generator (POV 1) records a new batch while an online subscriber listens
    orgs = (await async_client.get("/api/organizations?org_type=waste_generator")).json()
    assert len(orgs) > 0
    gen_id = orgs[0]["id"]

    async with event_broker.subscribe() as queue:
        create_resp = await async_client.post(
            "/api/batches",
            json={
                "generator_id": gen_id,
                "material_type": "HDPE",
                "weight_kg": 425.5,
                "contamination_pct": 2.5,
                "moisture_pct": 3.0,
                "physical_form": "Cacahan_Flake",
                "is_b3_flagged": False,
                "intake_source": "Manual_Form",
                "is_simulation_data": False,
            },
        )
        assert create_resp.status_code == 201
        created = create_resp.json()

        pushed_event = await asyncio.wait_for(queue.get(), timeout=2.0)
        assert pushed_event["event_type"] == "batch_created"
        assert pushed_event["source_pov"] == "waste_generator"
        assert "recycler_processor" in pushed_event["target_povs"]
        assert "environmental_auditor" in pushed_event["target_povs"]
        assert pushed_event["payload"]["batch_code"] == created["batch_code"]
        assert pushed_event["payload"]["weight_kg"] == created["weight_kg"]

    # 4. Verify polling fallback endpoint /api/events/recent also recorded the same mutation
    recent_resp = await async_client.get(f"/api/events/recent?since_id={base_rev}")
    assert recent_resp.status_code == 200
    events = recent_resp.json()["events"]
    assert any(
        ev["event_type"] == "batch_created"
        and ev["payload"].get("batch_code") == created["batch_code"]
        for ev in events
    )
