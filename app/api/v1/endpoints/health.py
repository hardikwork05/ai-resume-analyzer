from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
def health_check() -> dict[str, str]:
    """Lightweight readiness endpoint for local development and containers."""
    return {"status": "ok", "service": "ai-resume-analyzer"}
