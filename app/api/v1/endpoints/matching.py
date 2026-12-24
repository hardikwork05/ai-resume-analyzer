from fastapi import APIRouter, Depends

from app.core.dependencies import get_current_user
from app.schemas.matching import SemanticMatchResult
from app.schemas.resume import JobMatchRequest, JobMatchResponse
from app.services.matching_service import MatchingService, get_matching_service
from app.services.resume_service import ResumeService, get_resume_service

router = APIRouter(prefix="/matching")


@router.post("/resume/{resume_id}", response_model=JobMatchResponse)
async def match_resume_to_job(
    resume_id: str,
    payload: JobMatchRequest,
    current_user: dict = Depends(get_current_user),
    resume_service: ResumeService = Depends(get_resume_service),
    matching_service: MatchingService = Depends(get_matching_service),
) -> dict:
    resume_text = await resume_service.get_resume_text(resume_id, current_user["id"])
    result: SemanticMatchResult = matching_service.compare(resume_text, payload.job_description)
    return {
        "match_percentage": result.score,
        "matched_skills": result.matched_skills,
        "missing_skills": result.missing_skills,
        "recommendations": [result.explanation, *result.recommendations],
    }
