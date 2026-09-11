import json
import logging

from redis.exceptions import RedisError

from app.db.redis_client import get_redis_client

logger = logging.getLogger(__name__)


class CacheService:
    """Redis cache for expensive, repeatable analysis results.

    A cache is an optimisation, not a dependency. Every call used to propagate
    ``RedisError`` to the caller, so with Redis unreachable the resume analysis
    endpoint returned 500 rather than simply recomputing: a cache outage took
    down the feature it was meant to speed up.

    Reads and writes now degrade to a miss and a no-op, logged once per process
    so a persistent outage stays visible without flooding the log every request.
    """

    _outage_logged = False

    def __init__(self) -> None:
        self.redis = get_redis_client()

    @classmethod
    def _note_outage(cls, action: str, error: Exception) -> None:
        if not cls._outage_logged:
            logger.warning(
                "Cache unavailable (%s): %s. Continuing without caching.", action, error
            )
            cls._outage_logged = True

    async def get_json(self, key: str) -> dict | None:
        try:
            cached_value = await self.redis.get(key)
        except (RedisError, OSError) as exc:
            self._note_outage("read", exc)
            return None

        if not cached_value:
            return None

        try:
            return json.loads(cached_value)
        except json.JSONDecodeError:
            # A corrupt entry should not be more fatal than a missing one.
            logger.warning("Discarding malformed cache entry for %s", key)
            return None

    async def set_json(self, key: str, payload: dict, ttl_seconds: int = 3600) -> None:
        try:
            await self.redis.set(key, json.dumps(payload), ex=ttl_seconds)
        except (RedisError, OSError) as exc:
            self._note_outage("write", exc)


def get_cache_service() -> CacheService:
    return CacheService()
