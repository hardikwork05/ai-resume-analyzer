from fastapi import APIRouter

from app.api.v1.endpoints.analysis import router as analysis_router
from app.api.v1.endpoints.chat import router as chat_router
from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.matching import router as matching_router
from app.api.v1.endpoints.resumes import router as resumes_router
from app.api.v1.endpoints.users import router as users_router

api_router = APIRouter()
api_router.include_router(health_router, tags=["health"])
api_router.include_router(auth_router, tags=["auth"])
api_router.include_router(users_router, tags=["users"])
api_router.include_router(resumes_router, tags=["resumes"])
api_router.include_router(analysis_router, tags=["analysis"])
api_router.include_router(matching_router, tags=["matching"])
api_router.include_router(chat_router, tags=["chat"])
