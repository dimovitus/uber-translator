"""Unit tests for in-memory cache and job queue."""

import pytest

from infrastructure.cache import InMemoryCache, create_cache
from infrastructure.queue import InMemoryJobQueue, create_job_queue


@pytest.mark.asyncio
async def test_in_memory_cache_roundtrip():
    cache = InMemoryCache()
    await cache.set("key", "value")
    assert await cache.get("key") == "value"
    await cache.delete("key")
    assert await cache.get("key") is None


@pytest.mark.asyncio
async def test_in_memory_job_queue():
    queue = InMemoryJobQueue()
    job_id = await queue.enqueue("notify", {"user_id": "1"})
    job = await queue.dequeue()
    assert job is not None
    assert job["id"] == job_id
    assert job["name"] == "notify"


def test_create_cache_uses_memory_for_memory_url():
    cache = create_cache("memory://")
    assert isinstance(cache, InMemoryCache)


def test_create_job_queue_uses_memory_for_memory_url():
    queue = create_job_queue("memory://")
    assert isinstance(queue, InMemoryJobQueue)
