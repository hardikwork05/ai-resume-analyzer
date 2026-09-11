from datetime import datetime

from pydantic import BaseModel, EmailStr


class UserDocument(BaseModel):
    """Internal representation of a user stored in MongoDB."""

    id: str
    email: EmailStr
    hashed_password: str
    full_name: str
    headline: str | None = None
    bio: str | None = None
    created_at: datetime
    updated_at: datetime
