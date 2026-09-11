from collections.abc import AsyncIterator

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.core.config import settings

_mongo_client: AsyncIOMotorClient | None = None


def get_mongo_client() -> AsyncIOMotorClient:
    """Create one reusable MongoDB client for the application process.

    Motor is async, so the client is meant to be shared rather than recreated per request.
    """
    global _mongo_client
    if _mongo_client is None:
        _mongo_client = AsyncIOMotorClient(settings.mongodb_uri)
    return _mongo_client


def get_mongo_db() -> AsyncIOMotorDatabase:
    """Return the configured database handle."""
    return get_mongo_client()[settings.mongodb_db]


async def close_mongo_client() -> None:
    """Close the MongoDB client during shutdown."""
    global _mongo_client
    if _mongo_client is not None:
        _mongo_client.close()
        _mongo_client = None


async def init_mongo_indexes() -> None:
    """Create the indexes the application depends on.

    Indexes are part of the application bootstrap because the first request path
    should not pay the setup cost or rely on manual database preparation.
    """
    database = get_mongo_db()

    await database["users"].create_index("email", unique=True, name="users_email_unique")
    await database["resumes"].create_index("user_id", name="resumes_user_id")
    await database["resumes"].create_index("created_at", name="resumes_created_at")
