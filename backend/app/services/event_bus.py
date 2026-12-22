"""Thread-safe and asyncio-safe in-process event bus for real-time cross-POV synchronization."""

import asyncio
from collections import deque
from contextlib import asynccontextmanager
from datetime import datetime, timezone
import threading
from typing import Any, AsyncIterator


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


class RealtimeEventBroker:
    """Broadcasts committed DB mutations across connected POV sessions via SSE + polling fallback."""

    def __init__(self, history_size: int = 60) -> None:
        self._lock = threading.Lock()
        self._revision: int = 0
        self._history: deque[dict[str, Any]] = deque(maxlen=history_size)
        self._subscribers: set[tuple[asyncio.AbstractEventLoop, asyncio.Queue[dict[str, Any]]]] = set()

    def current_revision(self) -> int:
        with self._lock:
            return self._revision

    def get_recent_events(self, since_id: int = 0) -> dict[str, Any]:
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
        with self._lock:
            self._revision += 1
            event: dict[str, Any] = {
                "id": self._revision,
                "event_type": event_type,
                "source_pov": source_pov,
                "target_povs": target_povs,
                "title": title,
                "detail": detail,
                "payload": payload or {},
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            self._history.append(event)
            subs_snapshot = list(self._subscribers)

        for loop, queue in subs_snapshot:
            if not loop.is_closed():
                try:
                    loop.call_soon_threadsafe(_enqueue_nonblocking, queue, event)
                except RuntimeError:
                    # Loop closed concurrently while client disconnected.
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
