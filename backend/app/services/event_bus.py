"""Shared-DB + in-process event broker for real-time cross-POV synchronization."""

import asyncio
from collections import deque
from contextlib import asynccontextmanager
from datetime import datetime, timezone
import json
import threading
from typing import Any, AsyncIterator
from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError
import app.database as db_module
from app.models import SyncEvent


def _enqueue_nonblocking(queue: asyncio.Queue[dict[str, Any]], event: dict[str, Any]) -> None:
    if queue.full():
        try:
            queue.get_nowait()
        except asyncio.QueueEmpty:
            pass
    try:
        queue.put_nowait(event)
    except asyncio.QueueFull:
        pass


def _serialize_db_event(row: SyncEvent) -> dict[str, Any]:
    return {
        "id": row.id,
        "event_type": row.event_type,
        "source_pov": row.source_pov,
        "target_povs": json.loads(row.target_povs_json),
        "title": row.title,
        "detail": row.detail,
        "payload": json.loads(row.payload_json),
        "timestamp": row.created_at.isoformat() if row.created_at else datetime.now(timezone.utc).isoformat(),
    }


class RealtimeEventBroker:
    """Broadcasts committed DB mutations across connected POV clients via shared DB log + SSE queue."""

    def __init__(self, history_size: int = 60) -> None:
        self._lock = threading.Lock()
        self._revision: int = 0
        self._history: deque[dict[str, Any]] = deque(maxlen=history_size)
        self._subscribers: set[tuple[asyncio.AbstractEventLoop, asyncio.Queue[dict[str, Any]]]] = set()

    def current_revision(self) -> int:
        try:
            with db_module.SessionLocal() as db:
                max_id = db.query(func.coalesce(func.max(SyncEvent.id), 0)).scalar()
                return int(max_id or 0)
        except SQLAlchemyError:
            with self._lock:
                return self._revision

    def get_recent_events(self, since_id: int = 0, limit: int = 40) -> dict[str, Any]:
        try:
            with db_module.SessionLocal() as db:
                rows = (
                    db.query(SyncEvent)
                    .filter(SyncEvent.id > since_id)
                    .order_by(SyncEvent.id.asc())
                    .limit(limit)
                    .all()
                )
                max_id = db.query(func.coalesce(func.max(SyncEvent.id), 0)).scalar()
                return {
                    "revision": int(max_id or 0),
                    "events": [_serialize_db_event(r) for r in rows],
                }
        except SQLAlchemyError:
            with self._lock:
                events = [ev for ev in self._history if ev["id"] > since_id]
                return {"revision": self._revision, "events": events}

    def publish_event(
        self,
        *,
        event_type: str,
        source_pov: str,
        target_povs: list[str],
        title: str,
        detail: str,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload_dict = payload or {}
        now_utc = datetime.now(timezone.utc)
        persisted_event: dict[str, Any] | None = None

        try:
            with db_module.SessionLocal() as db:
                row = SyncEvent(
                    event_type=event_type,
                    source_pov=source_pov,
                    target_povs_json=json.dumps(target_povs, ensure_ascii=False),
                    title=title[:200],
                    detail=detail,
                    payload_json=json.dumps(payload_dict, ensure_ascii=False),
                    created_at=now_utc,
                )
                db.add(row)
                db.commit()
                db.refresh(row)
                persisted_event = _serialize_db_event(row)
        except SQLAlchemyError:
            persisted_event = None

        with self._lock:
            if persisted_event is not None:
                self._revision = max(self._revision, int(persisted_event["id"]))
                event = persisted_event
            else:
                self._revision += 1
                event = {
                    "id": self._revision,
                    "event_type": event_type,
                    "source_pov": source_pov,
                    "target_povs": target_povs,
                    "title": title,
                    "detail": detail,
                    "payload": payload_dict,
                    "timestamp": now_utc.isoformat(),
                }
            self._history.append(event)
            subs_snapshot = list(self._subscribers)

        for loop, queue in subs_snapshot:
            if not loop.is_closed():
                try:
                    loop.call_soon_threadsafe(_enqueue_nonblocking, queue, event)
                except RuntimeError:
                    pass

        return event

    @asynccontextmanager
    async def subscribe(self) -> AsyncIterator[asyncio.Queue[dict[str, Any]]]:
        loop = asyncio.get_running_loop()
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=100)
        entry = (loop, queue)
        with self._lock:
            self._subscribers.add(entry)
        try:
            yield queue
        finally:
            with self._lock:
                self._subscribers.discard(entry)


event_broker = RealtimeEventBroker()
