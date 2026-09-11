from collections.abc import Iterable

import numpy as np
import pandas as pd

from app.schemas.analysis import ResumeAnalysisReport, ResumeScoreBreakdown
from app.utils.text_analysis import SECTION_ALIASES, keyword_counts


class AnalysisService:
    """Heuristic analysis engine used before and alongside AI-generated insights."""

    def analyze_resume(self, resume_text: str) -> ResumeAnalysisReport:
        lower_text = resume_text.lower()
        counts = keyword_counts(resume_text)
        section_presence = self._section_presence(lower_text)

        breakdown = ResumeScoreBreakdown(
            structure=section_presence["structure"],
            skills=section_presence["skills"],
            experience=section_presence["experience"],
            education=section_presence["education"],
            projects=section_presence["projects"],
            ats=section_presence["ats"],
        )

        scores = np.array(list(breakdown.model_dump().values()), dtype=float)
        overall_score = round(float(scores.mean()), 2)
        strengths, weaknesses = self._summarize_sections(section_presence)
        recommendations = self._build_recommendations(section_presence, counts)

        return ResumeAnalysisReport(
            overall_score=overall_score,
            breakdown=breakdown,
            strengths=strengths,
            weaknesses=weaknesses,
            recommendations=recommendations,
        )

    def _section_presence(self, resume_text: str) -> dict[str, float]:
        detected = {
            section: any(alias in resume_text for alias in aliases)
            for section, aliases in SECTION_ALIASES.items()
        }

        frame = pd.DataFrame(
            [{"section": name, "present": value} for name, value in detected.items()]
        )
        structure_score = float(frame["present"].mean() * 100)
        ats_score = 100.0 if "linkedin" in resume_text or "github" in resume_text else 75.0

        return {
            "structure": structure_score,
            "skills": 100.0 if detected["skills"] else 30.0,
            "experience": 100.0 if detected["experience"] else 25.0,
            "education": 100.0 if detected["education"] else 30.0,
            "projects": 100.0 if detected["projects"] else 20.0,
            "ats": ats_score,
        }

    def _summarize_sections(self, section_presence: dict[str, float]) -> tuple[list[str], list[str]]:
        strengths = [section for section, score in section_presence.items() if score >= 75]
        weaknesses = [section for section, score in section_presence.items() if score < 75]
        return strengths, weaknesses

    def _build_recommendations(self, section_presence: dict[str, float], counts: Iterable[str] | None = None) -> list[str]:
        recommendations: list[str] = []
        if section_presence["skills"] < 75:
            recommendations.append("Add a dedicated technical skills section with tools, languages, and frameworks.")
        if section_presence["projects"] < 75:
            recommendations.append("Add project bullets that show scope, impact, and technologies used.")
        if section_presence["experience"] < 75:
            recommendations.append("Describe work experience with action verbs, metrics, and ownership.")
        if section_presence["ats"] < 75:
            recommendations.append("Include professional links such as GitHub and LinkedIn to improve ATS completeness.")
        if counts is not None:
            recommendations.append("Use repeated keywords from the target role naturally throughout the resume.")
        return recommendations


def get_analysis_service() -> AnalysisService:
    return AnalysisService()
