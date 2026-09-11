from pydantic import BaseModel


class ResumeScoreBreakdown(BaseModel):
    structure: float
    skills: float
    experience: float
    education: float
    projects: float
    ats: float


class ResumeAnalysisReport(BaseModel):
    overall_score: float
    breakdown: ResumeScoreBreakdown
    strengths: list[str]
    weaknesses: list[str]
    recommendations: list[str]
