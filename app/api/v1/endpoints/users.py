from fastapi import APIRouter, Depends, HTTPException, status

from app.core.dependencies import get_current_user
from app.schemas.user import UserProfileUpdate, UserPublic
from app.services.auth_service import AuthService, get_auth_service

router = APIRouter(prefix="/users")


@router.get("/me", response_model=UserPublic)
async def get_profile(current_user: dict = Depends(get_current_user)) -> dict:
    return current_user


@router.put("/me", response_model=UserPublic)
async def update_profile(
    payload: UserProfileUpdate,
    current_user: dict = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service),
) -> dict:
    try:
        return await auth_service.update_profile(current_user["id"], payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
