from app.schemas.matching import SemanticMatchResult
from app.utils.skills import CATEGORY_LABELS, category_of, extract_skills


class MatchingService:
    """Compare a resume against a job description on the skills it names.

    The score is *coverage of what the job asks for*: of the skills named in the
    job description, how many appear in the resume. The previous implementation
    used Jaccard similarity over every token in both documents, which had two
    problems — the union included every resume-only word, so a longer resume
    scored worse for no reason, and the result could not say which skills were
    missing, which is the only part a candidate can act on.
    """

    #: A job description shorter than this rarely names enough to score fairly.
    MIN_SKILLS_FOR_SCORE = 3

    def compare(self, resume_text: str, job_description: str) -> SemanticMatchResult:
        resume_skills = extract_skills(resume_text)
        job_skills = extract_skills(job_description)

        if not job_skills:
            return SemanticMatchResult(
                score=0.0,
                explanation=(
                    "No recognised skills were found in the job description, so there is "
                    "nothing to score against. Paste the requirements section."
                ),
            )

        resume_set = set(resume_skills)
        matched = [s for s in job_skills if s in resume_set]
        missing = [s for s in job_skills if s not in resume_set]
        extra = [s for s in resume_skills if s not in set(job_skills)]

        score = round((len(matched) / len(job_skills)) * 100, 1)

        explanation = (
            f"The job description names {len(job_skills)} recognised skills. "
            f"Your resume covers {len(matched)} of them."
        )
        if len(job_skills) < self.MIN_SKILLS_FOR_SCORE:
            explanation += (
                " That is a small sample, so treat the percentage as indicative only."
            )

        return SemanticMatchResult(
            score=score,
            explanation=explanation,
            matched_skills=matched,
            missing_skills=missing,
            extra_skills=extra,
            recommendations=self._recommend(matched, missing, extra),
        )

    def _recommend(
        self, matched: list[str], missing: list[str], extra: list[str]
    ) -> list[str]:
        out: list[str] = []

        if missing:
            by_category: dict[str, list[str]] = {}
            for skill in missing:
                by_category.setdefault(category_of(skill), []).append(skill)
            # Lead with whichever area has the largest gap: that is where a
            # rewrite or a project buys the most.
            area, skills = max(by_category.items(), key=lambda kv: len(kv[1]))
            label = CATEGORY_LABELS.get(area, area)
            out.append(
                f"Biggest gap is {label.lower()}: {', '.join(skills[:4])}. "
                "If you have used any of these, name them explicitly. A reader "
                "who scans for keywords will not infer them."
            )

        if extra:
            out.append(
                f"Your resume leads with {', '.join(extra[:4])}, which this job does "
                "not ask for. Move the relevant work up and these down."
            )

        if matched and not missing:
            out.append(
                "Every skill this job names appears in your resume. Make sure the "
                "most important ones appear in the top third of the page."
            )

        if not matched:
            out.append(
                "None of the job's named skills appear in your resume. Check you "
                "pasted the right role before rewriting anything."
            )

        return out


def get_matching_service() -> MatchingService:
    return MatchingService()
