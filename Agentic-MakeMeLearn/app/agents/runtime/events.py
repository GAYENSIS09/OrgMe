"""Shared Redis event stream with an in-process fallback for agent runs.

Run events are persisted briefly in Redis so an API process can stream events
produced by a separate Celery worker. Local queues remain as a fallback.
"""

from __future__ import annotations

import asyncio
import json
import logging
from collections import defaultdict
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.core.config import get_settings

_END = "__end__"
_KEEPALIVE_SECONDS = 15
logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RunEvent:
    type: str
    data: dict[str, Any]
    at: str

    def sse(self) -> str:
        payload = json.dumps(
            {"type": self.type, "data": self.data, "at": self.at},
            ensure_ascii=False,
            default=str,
        )
        return f"event: {self.type}\ndata: {payload}\n\n"


class RunEventBus:
    """Fan-out of run events with one queue per SSE subscriber."""

    def __init__(
        self,
        *,
        keepalive_seconds: int = _KEEPALIVE_SECONDS,
        redis_url: str | None = None,
    ) -> None:
        self._subscribers: dict[str, set[asyncio.Queue[RunEvent]]] = defaultdict(set)
        self._tasks: dict[str, asyncio.Task[Any]] = {}
        self._closed: set[str] = set()
        self.keepalive_seconds = keepalive_seconds
        self.redis_url = redis_url

    def register_task(self, run_id: str, task: asyncio.Task[Any] | None) -> None:
        if task is not None:
            self._tasks[run_id] = task

    def unregister_task(self, run_id: str) -> None:
        self._tasks.pop(run_id, None)

    def cancel_task(self, run_id: str) -> bool:
        task = self._tasks.get(run_id)
        if task is None or task.done():
            return False
        task.cancel()
        return True

    def subscribe(self, run_id: str) -> asyncio.Queue[RunEvent]:
        queue: asyncio.Queue[RunEvent] = asyncio.Queue()
        self._subscribers[run_id].add(queue)
        if run_id in self._closed:
            queue.put_nowait(RunEvent(_END, {}, self._now()))
        return queue

    def unsubscribe(self, run_id: str, queue: asyncio.Queue[RunEvent]) -> None:
        self._subscribers.get(run_id, set()).discard(queue)
        if not self._subscribers.get(run_id):
            self._subscribers.pop(run_id, None)

    async def publish(self, run_id: str, event_type: str, **data: Any) -> None:
        event = RunEvent(event_type, data, self._now())
        for queue in tuple(self._subscribers.get(run_id, ())):
            queue.put_nowait(event)
        if event_type == "resumed":
            self._closed.discard(run_id)
        if event_type in {"succeeded", "failed", "interrupted", "cancelled"}:
            self._closed.add(run_id)
            for queue in tuple(self._subscribers.get(run_id, ())):
                queue.put_nowait(RunEvent(_END, {}, self._now()))
        if self.redis_url:
            client = Redis.from_url(self.redis_url, decode_responses=True)
            try:
                key = self._stream_key(run_id)
                if event_type == "resumed":
                    # The previous interrupt cycle ended the stream with an END
                    # marker; a fresh subscriber must not stop on it.
                    await client.delete(key)
                await client.xadd(
                    key,
                    {
                        "payload": json.dumps(
                            {"type": event.type, "data": event.data, "at": event.at},
                            ensure_ascii=False,
                            default=str,
                        )
                    },
                    maxlen=200,
                    approximate=True,
                )
                await client.expire(key, 86_400)
                if event_type in {"succeeded", "failed", "interrupted", "cancelled"}:
                    await client.xadd(key, {"payload": json.dumps({"type": _END})})
            except RedisError as exc:
                # The SQL run status and local queues remain available if Redis
                # is temporarily down; the mobile status poll is a second path.
                logger.warning("Could not publish run event to Redis: %s", exc)
            finally:
                await client.aclose()

    async def stream(self, run_id: str) -> AsyncIterator[str]:
        queue = self.subscribe(run_id)
        client: Redis | None = None
        try:
            yield RunEvent("connected", {"run_id": run_id}, self._now()).sse()
            if self.redis_url:
                # XREAD blocks for keepalive_seconds. Keep the socket timeout
                # longer than that Redis-side block; otherwise a client
                # timeout tears down cross-process SSE after the first idle
                # interval (Memurai reports this as a 5s read timeout).
                client = Redis.from_url(
                    self.redis_url,
                    decode_responses=True,
                    socket_connect_timeout=5,
                    socket_timeout=max(30, self.keepalive_seconds + 10),
                )
                cursor = "0-0"
                failures = 0
                while True:
                    try:
                        rows = await client.xread(
                            {self._stream_key(run_id): cursor},
                            block=self.keepalive_seconds * 1000,
                            count=100,
                        )
                    except RedisError as exc:
                        # Do not permanently switch to the local queue after
                        # one transient Redis error: the agent usually runs in
                        # Celery, so its events only exist in the Redis stream.
                        failures += 1
                        if failures == 1 or failures % 12 == 0:
                            logger.warning(
                                "Could not read run events from Redis; retrying "
                                "(run_id=%s, consecutive_failures=%s): %s",
                                run_id,
                                failures,
                                exc,
                            )
                        while not queue.empty():
                            local_event = queue.get_nowait()
                            if local_event.type == _END:
                                return
                            yield local_event.sse()
                        yield ": keepalive\n\n"
                        await asyncio.sleep(min(failures, 5))
                        continue

                    failures = 0
                    if not rows:
                        yield ": keepalive\n\n"
                        continue
                    for _, entries in rows:
                        for entry_id, fields in entries:
                            cursor = entry_id
                            try:
                                payload = json.loads(fields["payload"])
                            except (ValueError, KeyError, TypeError) as exc:
                                logger.warning(
                                    "Skipping malformed run event (run_id=%s, "
                                    "entry_id=%s): %s",
                                    run_id,
                                    entry_id,
                                    exc,
                                )
                                continue
                            if payload.get("type") == _END:
                                return
                            event = RunEvent(
                                payload["type"],
                                payload.get("data", {}),
                                payload.get("at", self._now()),
                            )
                            yield event.sse()
                # Kept for clients where Redis is intentionally disabled.
                # With Redis configured, the retry loop above must remain
                # active to observe events published by another process.
            while True:
                try:
                    event = await asyncio.wait_for(
                        queue.get(), timeout=self.keepalive_seconds
                    )
                except TimeoutError:
                    yield ": keepalive\n\n"
                    continue
                if event.type == _END:
                    return
                yield event.sse()
        finally:
            if client is not None:
                await client.aclose()
            self.unsubscribe(run_id, queue)

    @staticmethod
    def _now() -> str:
        return datetime.now(UTC).isoformat()

    @staticmethod
    def _stream_key(run_id: str) -> str:
        return f"agent-run-events:{run_id}"


run_event_bus = RunEventBus(redis_url=get_settings().redis_url)

__all__ = ["RunEvent", "RunEventBus", "run_event_bus"]
