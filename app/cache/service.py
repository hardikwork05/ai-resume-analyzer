import json

from app.db.redis_client import get_redis_client


class CacheService:
    """Simple Redis cache used for expensive, repeatable analysis results."""

    def __init__(self) -> None:
        self.redis = get_redis_client()

    async def get_json(self, key: str) -> dict | None:
        cached_value = await self.redis.get(key)
        return json.loads(cached_value) if cached_value else None

    async def set_json(self, key: str, payload: dict, ttl_seconds: int = 3600) -> None:
        await self.redis.set(key, json.dumps(payload), ex=ttl_seconds)


def get_cache_service() -> CacheService:
    return CacheService()
