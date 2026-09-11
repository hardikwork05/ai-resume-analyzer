from datetime import datetime

from pydantic import BaseModel, Field


class ResumeMetadata(BaseModel):
    id: str
    user_id: str
    filename: str
    content_type: str
    text_length: int
    created_at: datetime


class ResumeUploadResponse(BaseModel):
    message: str
    resume: ResumeMetadata


class ResumeAnalysisResponse(BaseModel):
    resume_id: str
    overall_score: float
    strengths: list[str]
    weaknesses: list[str]
    ats_issues: list[str]
    recommendations: list[str]


class JobMatchRequest(BaseModel):
    job_description: str = Field(min_length=50)


class JobMatchResponse(BaseModel):
    match_percentage: float
    matched_skills: list[str]
    missing_skills: list[str]
    recommendations: list[str]


class CareerChatRequest(BaseModel):
    question: str = Field(min_length=5)
    resume_id: str | None = None


class CareerChatResponse(BaseModel):
    answer: str
