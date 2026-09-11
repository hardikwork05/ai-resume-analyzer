from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class UserProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=100)
    headline: str | None = Field(default=None, max_length=160)
    bio: str | None = Field(default=None, max_length=1000)


class UserPublic(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    headline: str | None = None
    bio: str | None = None
    created_at: datetime
    updated_at: datetime
