"""Background job queue backed by Redis."""

from __future__ import annotations

import json
from typing import Any
from uuid import uuid4


class JobQueue:
    """Simple Redis list queue for background jobs."""

    _QUEUE_KEY = "vocab_bot:jobs"

    def __init__(self, redis_url: str) -> None:
        from redis.asyncio import Redis

        self._redis = Redis.from_url(redis_url, decode_responses=True)

    async def enqueue(self, job_name: str, payload: dict[str, Any]) -> str:
        job_id = str(uuid4())
        body = json.dumps({"id": job_id, "name": job_name, "payload": payload})
        await self._redis.rpush(self._QUEUE_KEY, body)
        return job_id

    async def dequeue(self, *, timeout_sec: int = 0) -> dict[str, Any] | None:
        if timeout_sec > 0:
            item = await self._redis.blpop(self._QUEUE_KEY, timeout=timeout_sec)
            if item is None:
                return None
            _, raw = item
        else:
            raw = await self._redis.lpop(self._QUEUE_KEY)
            if raw is None:
                return None
        return json.loads(raw)

    async def close(self) -> None:
        await self._redis.aclose()


class InMemoryJobQueue:
    """In-process queue for local development without Redis."""

    def __init__(self) -> None:
        self._items: list[dict[str, Any]] = []

    async def enqueue(self, job_name: str, payload: dict[str, Any]) -> str:
        job_id = str(uuid4())
        self._items.append({"id": job_id, "name": job_name, "payload": payload})
        return job_id

    async def dequeue(self, *, timeout_sec: int = 0) -> dict[str, Any] | None:
        if not self._items:
            return None
        return self._items.pop(0)

    async def close(self) -> None:
        self._items.clear()


def create_job_queue(redis_url: str) -> JobQueue | InMemoryJobQueue:
    if redis_url in ("", "memory://"):
        return InMemoryJobQueue()
    return JobQueue(redis_url)
