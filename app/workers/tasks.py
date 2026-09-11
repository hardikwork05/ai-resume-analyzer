from app.services.analysis_service import get_analysis_service
from app.services.embedding_service import embed_resume_sync
from app.workers.celery_app import celery_app


@celery_app.task(name="resume.analyze")
def analyze_resume_task(resume_text: str) -> dict:
    """Run heuristic resume analysis in the background."""
    analysis = get_analysis_service().analyze_resume(resume_text)
    return analysis.model_dump()


@celery_app.task(name="resume.embed")
def generate_resume_embedding_task(resume_text: str) -> int:
    """Generate and store an embedding asynchronously."""
    return embed_resume_sync(resume_text)
