from collections.abc import Sequence

from app.schemas.matching import SemanticMatchResult
from app.utils.text_analysis import keyword_counts, split_words


class MatchingService:
    """Compare a resume with a job description using lightweight semantic signals."""

    def compare(self, resume_text: str, job_description: str) -> SemanticMatchResult:
        resume_tokens = set(split_words(resume_text))
        job_tokens = set(split_words(job_description))

        if not resume_tokens or not job_tokens:
            return SemanticMatchResult(score=0.0, explanation="Insufficient text for comparison")

        overlap = resume_tokens & job_tokens
        union = resume_tokens | job_tokens
        score = round((len(overlap) / len(union)) * 100, 2)
        return SemanticMatchResult(
            score=score,
            explanation=f"Compared {len(overlap)} shared keywords against {len(union)} total unique terms.",
        )


def get_matching_service() -> MatchingService:
    return MatchingService()
