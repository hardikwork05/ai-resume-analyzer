"""The matcher's job is to name the skills a resume is missing for a role."""

from app.services.matching_service import MatchingService

RESUME = """
Backend engineer. Built Python and FastAPI services deployed on AWS with Docker.
Postgres and Redis for storage. Wrote the CI/CD pipeline in GitHub Actions.
Some React and TypeScript on internal tools.
"""

JOB = """
We are hiring a platform engineer. You will work in Python on Kubernetes,
manage infrastructure with Terraform, and build streaming pipelines with Kafka.
Experience with Docker and CI/CD required. Familiarity with AWS is a plus.
"""


def test_matched_and_missing_are_split_correctly():
    result = MatchingService().compare(RESUME, JOB)

    assert "Python" in result.matched_skills
    assert "Docker" in result.matched_skills
    assert "AWS" in result.matched_skills

    assert "Kubernetes" in result.missing_skills
    assert "Terraform" in result.missing_skills
    assert "Kafka" in result.missing_skills

    # A skill cannot be both.
    assert not set(result.matched_skills) & set(result.missing_skills)


def test_score_is_coverage_of_the_job_not_document_overlap():
    result = MatchingService().compare(RESUME, JOB)
    total = len(result.matched_skills) + len(result.missing_skills)
    assert result.score == round(len(result.matched_skills) / total * 100, 1)


def test_a_longer_resume_is_not_penalised():
    padded = RESUME + "\n" + ("Delivered measurable business outcomes. " * 200)
    assert MatchingService().compare(padded, JOB).score == (
        MatchingService().compare(RESUME, JOB).score
    )


def test_resume_only_skills_are_reported_as_extra():
    result = MatchingService().compare(RESUME, JOB)
    assert "React" in result.extra_skills
    assert "React" not in result.missing_skills


def test_job_description_with_no_recognised_skills_scores_zero_and_says_why():
    result = MatchingService().compare(RESUME, "We want a hard working team player.")
    assert result.score == 0.0
    assert "nothing to score" in result.explanation


def test_perfect_coverage_scores_100():
    result = MatchingService().compare("Python Docker Kubernetes", "Need Python, Docker, Kubernetes")
    assert result.score == 100.0
    assert result.missing_skills == []
