"""Server-Sent Events (SSE) stream and polling endpoints for live cross-POV synchronization."""

import asyncio
import json
from fastapi import APIRouter, Query, Request
from fastapi.responses import StreamingResponse
from app.services.event_bus import event_broker

router = APIRouter(prefix="/api/events", tags=["Realtime Cross-POV Sync"])


@router.get("/recent")
def get_recent_sync_events(since_id: int = Query(default=0, ge=0)):
    """Return committed cross-POV events newer than `since_id` (polling fallback & state inspection)."""
    return event_broker.get_recent_events(since_id=since_id)


@router.get("/stream")
async def stream_realtime_events(
    request: Request,
    snapshot: bool = Query(default=False, description="Emit initial connected frame and close immediately."),
):
    """Push committed mutations to online Penghasil, Pengolah, and Auditor clients via SSE."""

    async def _event_generator():
        initial_payload = json.dumps(
            {"revision": event_broker.current_revision(), "status": "live"},
            ensure_ascii=False,
        )
        yield f"event: connected\ndata: {initial_payload}\n\n"
        if snapshot:
            return

        async with event_broker.subscribe() as queue:
            while True:
                if await request.is_disconnected():
                    break
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=20.0)
                    yield (
                        f"id: {event['id']}\n"
                        f"event: circulartrace\n"
                        f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
                    )
                except asyncio.TimeoutError:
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
