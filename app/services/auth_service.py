from collections.abc import Awaitable, Callable
from datetime import datetime, timezone

from bson import ObjectId

from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.db.mongodb import get_mongo_db
from app.schemas.auth import LoginRequest, RegisterRequest
from app.schemas.user import UserProfileUpdate


def _serialize_user(document: dict) -> dict:
    return {
        "id": str(document["_id"]),
        "email": document["email"],
        "full_name": document["full_name"],
        "headline": document.get("headline"),
        "bio": document.get("bio"),
        "created_at": document["created_at"],
        "updated_at": document["updated_at"],
    }


class AuthService:
    """Encapsulates authentication and user profile operations."""

    def __init__(self) -> None:
        self.collection = get_mongo_db()["users"]

    async def get_user_by_email(self, email: str) -> dict | None:
        document = await self.collection.find_one({"email": email.lower().strip()})
        return _serialize_user(document) if document else None

    async def get_user_by_id(self, user_id: str) -> dict | None:
        try:
            mongo_id = ObjectId(user_id)
        except Exception as exc:  # noqa: BLE001 - normalize id errors into service errors
            raise ValueError("Invalid user id") from exc

        document = await self.collection.find_one({"_id": mongo_id})
        return _serialize_user(document) if document else None

    async def register_user(self, payload: RegisterRequest) -> dict:
        existing_user = await self.collection.find_one({"email": payload.email.lower().strip()})
        if existing_user is not None:
            raise ValueError("Email already registered")

        now = datetime.now(timezone.utc)
        document = {
            "email": payload.email.lower().strip(),
            "hashed_password": hash_password(payload.password),
            "full_name": payload.full_name.strip(),
            "headline": None,
            "bio": None,
            "created_at": now,
            "updated_at": now,
        }
        result = await self.collection.insert_one(document)
        created_user = await self.collection.find_one({"_id": result.inserted_id})
        return _serialize_user(created_user)

    async def login_user(self, payload: LoginRequest) -> str:
        user_document = await self.collection.find_one({"email": payload.email.lower().strip()})
        if user_document is None:
            raise ValueError("Invalid email or password")

        if not verify_password(payload.password, user_document["hashed_password"]):
            raise ValueError("Invalid email or password")

        return create_access_token(subject=str(user_document["_id"]), expires_minutes=settings.access_token_expire_minutes)

    async def update_profile(self, user_id: str, payload: UserProfileUpdate) -> dict:
        update_data = payload.model_dump(exclude_none=True)
        update_data["updated_at"] = datetime.now(timezone.utc)
        try:
            mongo_id = ObjectId(user_id)
        except Exception as exc:  # noqa: BLE001 - normalize id errors into service errors
            raise ValueError("Invalid user id") from exc

        await self.collection.update_one({"_id": mongo_id}, {"$set": update_data})
        updated_user = await self.collection.find_one({"_id": mongo_id})
        if updated_user is None:
            raise ValueError("User not found")
        return _serialize_user(updated_user)


def get_auth_service() -> AuthService:
    """Dependency factory used by FastAPI."""
    return AuthService()
