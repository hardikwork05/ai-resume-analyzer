from fastapi import APIRouter, Depends

from app.core.dependencies import get_current_user
from app.schemas.resume import CareerChatRequest, CareerChatResponse
from app.services.career_service import CareerAssistantService, get_career_assistant_service

router = APIRouter(prefix="/chat")


@router.post("/career", response_model=CareerChatResponse)
async def career_chat(
    payload: CareerChatRequest,
    current_user: dict = Depends(get_current_user),
    career_service: CareerAssistantService = Depends(get_career_assistant_service),
) -> dict:
    answer = await career_service.answer_question(payload.question, current_user["id"], payload.resume_id)
    return {"answer": answer}
