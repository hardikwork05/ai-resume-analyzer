from pydantic import BaseModel


class SkillGap(BaseModel):
    name: str
    category: str


class SemanticMatchResult(BaseModel):
    score: float
    explanation: str
    matched_skills: list[str] = []
    missing_skills: list[str] = []
    extra_skills: list[str] = []
    recommendations: list[str] = []
