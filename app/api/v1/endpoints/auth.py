"""Authentication API endpoints — register, login, and current user.

AUTHENTICATION FLOW:
--------------------
1. User registers: POST /auth/register → creates account, returns user profile
2. User logs in:   POST /auth/login    → validates credentials, returns JWT token
3. User accesses:  GET  /auth/me       → sends JWT in header, gets profile back

JWT (JSON Web Token):
- A signed string containing the user's ID and expiration time
- The server signs it with a SECRET_KEY so it can't be forged
- The client sends it in every request: Authorization: Bearer <token>
- The server verifies the signature and extracts the user ID

WHY JWT vs SESSIONS:
- Sessions store state on the server (requires sticky sessions or Redis)
- JWTs are STATELESS — the token itself contains all needed info
- JWTs scale better because any server can verify the token
- Trade-off: You can't easily revoke a JWT (sessions can be deleted)

SECURITY NOTE:
--------------
In production, you'd also add:
- Refresh tokens (so access tokens can be short-lived)
- Rate limiting on login (prevent brute-force attacks)
- Account lockout after N failed attempts
- Password complexity requirements
"""

from fastapi import APIRouter, Depends, status

from app.core.dependencies import get_current_user
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.user import UserPublic
from app.services.auth_service import AuthService, get_auth_service

router = APIRouter(prefix="/auth")


@router.post("/register", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> dict:
    """Register a new user account.

    The password is hashed with bcrypt before storage — we NEVER store
    raw passwords. Even if the database is breached, passwords stay safe.

    NOTE: No try/except here! The global error handler in error_handlers.py
    catches ValueError from auth_service.register_user() and converts it
    to a 400 Bad Request response automatically. This keeps route handlers
    clean and focused on the happy path.
    """
    return await auth_service.register_user(payload)


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    """Authenticate a user and return a JWT access token.

    The token should be included in subsequent requests as:
        Authorization: Bearer <access_token>
    """
    token = await auth_service.login_user(payload)
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserPublic)
async def me(current_user: dict = Depends(get_current_user)) -> dict:
    """Return the profile of the currently authenticated user.

    This endpoint is useful for:
    1. Frontend apps to verify the token is still valid
    2. Displaying the user's profile information
    3. Testing that authentication is working correctly
    """
    return current_user
