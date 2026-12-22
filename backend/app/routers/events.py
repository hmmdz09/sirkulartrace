"""Server-Sent Events (SSE) stream and polling endpoints for live cross-POV synchronization."""

import asyncio
import json
import os
import time
from fastapi import APIRouter, Query, Request
from fastapi.responses import StreamingResponse
from app.services.event_bus import event_broker

router = APIRouter(prefix="/api/events", tags=["Realtime Cross-POV Sync"])


@router.get("/recent")
def get_recent_sync_events(since_id: int = Query(default=0, ge=0)):
    """Return committed cross-POV events newer than `since_id` (polling fallback & multi-instance catchup)."""
    return event_broker.get_recent_events(since_id=since_id)


@router.get("/stream")
async def stream_realtime_events(
    request: Request,
    snapshot: bool = Query(default=False, description="Emit initial connected frame and close immediately."),
):
    """Push committed mutations to online Penghasil, Pengolah, and Auditor clients via SSE."""

    async def _event_generator():
        last_sent_id = event_broker.current_revision()
        initial_payload = json.dumps(
            {"revision": last_sent_id, "status": "live"},
            ensure_ascii=False,
        )
        yield f"event: connected\ndata: {initial_payload}\n\n"
        if snapshot:
            return

        started_at = time.monotonic()
        is_serverless = bool(os.environ.get("VERCEL"))
        max_stream_sec = 220.0 if is_serverless else 86400.0
        keepalive_ticks = 0

        async with event_broker.subscribe() as queue:
            while True:
                if await request.is_disconnected():
                    break
                if time.monotonic() - started_at > max_stream_sec:
                    break
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=2.0)
                    ev_id = int(event["id"])
                    if ev_id > last_sent_id:
                        last_sent_id = ev_id
                        yield (
                            f"id: {ev_id}\n"
                            f"event: circulartrace\n"
                            f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
                        )
                except asyncio.TimeoutError:
                    # Catch events committed on sibling serverless instances via shared DB table.
                    missed = event_broker.get_recent_events(since_id=last_sent_id)
                    if missed["events"]:
                        for ev in missed["events"]:
                            ev_id = int(ev["id"])
                            if ev_id > last_sent_id:
                                last_sent_id = ev_id
                                yield (
                                    f"id: {ev_id}\n"
                                    f"event: circulartrace\n"
                                    f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"
                                )
                        keepalive_ticks = 0
                    else:
                        keepalive_ticks += 1
                        if keepalive_ticks >= 10:
                            keepalive_ticks = 0
                            yield ": keepalive\n\n"
                except asyncio.CancelledError:
                    break

    return StreamingResponse(
        _event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
