from datetime import datetime, timedelta, timezone

import bcrypt
from jose import jwt

from app.core.config import settings

# bcrypt is used directly rather than through passlib.
#
# passlib 1.7.4 (its last release, 2020) reads `bcrypt.__about__.__version__`,
# which bcrypt removed in 4.1. Version detection then raises, and passlib masks
# the failure behind "password cannot be longer than 72 bytes" — which is wrong
# and unactionable for an 8-character password. The effect was that registration
# failed for every user.
#
# bcrypt's own API is two functions, so the dependency bought nothing.

# bcrypt hashes at most 72 bytes and silently ignores the rest, which would make
# two different long passwords interchangeable. Reject instead of truncating.
MAX_PASSWORD_BYTES = 72


class PasswordTooLongError(ValueError):
    """Raised when a password exceeds what bcrypt can represent."""

    def __init__(self) -> None:
        super().__init__(
            f"Password must be at most {MAX_PASSWORD_BYTES} bytes "
            "(roughly 72 characters, fewer if it contains emoji or accents)."
        )


def hash_password(password: str) -> str:
    """Hash a raw password before storing it in MongoDB."""
    raw = password.encode("utf-8")
    if len(raw) > MAX_PASSWORD_BYTES:
        raise PasswordTooLongError
    return bcrypt.hashpw(raw, bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Compare a user-entered password against the stored hash."""
    raw = plain_password.encode("utf-8")
    if len(raw) > MAX_PASSWORD_BYTES:
        return False
    try:
        return bcrypt.checkpw(raw, hashed_password.encode("utf-8"))
    except ValueError:
        # Stored value is not a valid bcrypt hash.
        return False


def create_access_token(subject: str, expires_minutes: int | None = None) -> str:
    """Create a signed JWT access token.

    The `sub` claim stores the user id so protected routes can resolve the user later.
    """
    expire_delta = timedelta(minutes=expires_minutes or settings.access_token_expire_minutes)
    expires_at = datetime.now(timezone.utc) + expire_delta
    payload = {"sub": subject, "exp": expires_at}
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


def decode_access_token(token: str) -> dict[str, str]:
    """Decode a JWT access token."""
    return jwt.decode(token, settings.secret_key, algorithms=["HS256"])
