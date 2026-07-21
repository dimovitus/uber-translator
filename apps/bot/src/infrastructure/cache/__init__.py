"""Redis and in-memory cache adapters."""

from __future__ import annotations

from domain.ports import ICache


class InMemoryCache(ICache):
    def __init__(self) -> None:
        self._store: dict[str, str] = {}

    async def get(self, key: str) -> str | None:
        return self._store.get(key)

    async def set(self, key: str, value: str, ttl_sec: int | None = None) -> None:
        self._store[key] = value

    async def delete(self, key: str) -> None:
        self._store.pop(key, None)

    async def close(self) -> None:
        self._store.clear()


class RedisCache(ICache):
    def __init__(self, redis_url: str) -> None:
        from redis.asyncio import Redis

        self._redis = Redis.from_url(redis_url, decode_responses=True)

    async def get(self, key: str) -> str | None:
        return await self._redis.get(key)

    async def set(self, key: str, value: str, ttl_sec: int | None = None) -> None:
        if ttl_sec is not None:
            await self._redis.setex(key, ttl_sec, value)
        else:
            await self._redis.set(key, value)

    async def delete(self, key: str) -> None:
        await self._redis.delete(key)

    async def close(self) -> None:
        await self._redis.aclose()


def create_cache(redis_url: str) -> ICache:
    if redis_url in ("", "memory://"):
        return InMemoryCache()
    return RedisCache(redis_url)
