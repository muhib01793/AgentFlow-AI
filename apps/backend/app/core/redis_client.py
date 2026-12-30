"""Redis client with safe in-memory fallback for local dev/testing without Redis."""

import asyncio
import time
from typing import Optional
import redis.asyncio as aioredis

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger("agentflow.redis")


class InMemoryCache:
    def __init__(self) -> None:
        self._store: dict[str, tuple[str, Optional[float]]] = {}

    async def get(self, key: str) -> Optional[str]:
        item = self._store.get(key)
        if not item:
            return None
        val, exp = item
        if exp is not None and time.time() > exp:
            del self._store[key]
            return None
        return val

    async def set(self, key: str, value: str, ex: Optional[int] = None) -> bool:
        exp = time.time() + ex if ex else None
        self._store[key] = (value, exp)
        return True

    async def incr(self, key: str) -> int:
        cur = await self.get(key)
        nxt = int(cur or 0) + 1
        exp = self._store[key][1] if key in self._store else None
        self._store[key] = (str(nxt), exp)
        return nxt

    async def expire(self, key: str, seconds: int) -> bool:
        if key in self._store:
            val, _ = self._store[key]
            self._store[key] = (val, time.time() + seconds)
            return True
        return False

    async def ping(self) -> bool:
        return True


class RedisManager:
    def __init__(self) -> None:
        self._client: Optional[aioredis.Redis] = None
        self._fallback = InMemoryCache()
        self._use_fallback = False

    async def get_client(self):
        if self._use_fallback:
            return self._fallback
        if self._client is None:
            try:
                client = aioredis.from_url(settings.REDIS_URL, decode_responses=True, socket_connect_timeout=1)
                await asyncio.wait_for(client.ping(), timeout=1.0)
                self._client = client
                logger.info("Connected to Redis")
            except Exception:
                logger.warning("Redis unavailable at %s; using in-memory cache fallback", settings.REDIS_URL)
                self._use_fallback = True
                return self._fallback
        return self._client

    async def close(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None


redis_manager = RedisManager()
