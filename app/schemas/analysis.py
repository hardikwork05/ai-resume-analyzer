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
    #: Parsing and formatting problems that cost the candidate before a human reads it.
    ats_issues: list[str] = []
    #: Skills the vocabulary recognised in the resume, for the UI to show back.
    detected_skills: list[str] = []
