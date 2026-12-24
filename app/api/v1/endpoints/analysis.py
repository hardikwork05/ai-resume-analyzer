"""Resume analysis API endpoints.

CACHING STRATEGY:
-----------------
Resume analysis is an EXPENSIVE operation (especially AI-powered analysis).
The same resume will always produce the same heuristic analysis, so we
cache the result in Redis with a 30-minute TTL.

Cache key format: "analysis:{resume_id}"
This is called NAMESPACING — prefixing keys with a category prevents
collisions. Without namespacing, "abc123" could mean a resume, a user,
or a task result.

CACHE-ASIDE PATTERN (used here):
1. Check the resume belongs to the caller
2. Check cache → if hit, return cached result
3. If miss → compute result
4. Store in cache for next time
5. Return result

This is the most common caching pattern. Alternatives:
- Write-through: Update cache on every write (more consistent, more writes)
- Write-behind: Update cache, then async update database (risky if cache fails)
"""

from fastapi import APIRouter, Depends

from app.core.dependencies import get_current_user
from app.cache.service import CacheService, get_cache_service
from app.schemas.analysis import ResumeAnalysisReport
from app.services.analysis_service import AnalysisService, get_analysis_service
from app.services.resume_service import ResumeService, get_resume_service

router = APIRouter(prefix="/analysis")


@router.get("/resume/{resume_id}", response_model=ResumeAnalysisReport)
async def analyze_resume(
    resume_id: str,
    current_user: dict = Depends(get_current_user),
    resume_service: ResumeService = Depends(get_resume_service),
    analysis_service: AnalysisService = Depends(get_analysis_service),
    cache_service: CacheService = Depends(get_cache_service),
) -> dict:
    """Analyze a resume using heuristic scoring.

    Checks for section presence (skills, experience, education, projects),
    evaluates ATS readiness, and generates recommendations.

    Results are cached in Redis for 30 minutes to avoid redundant computation.
    """
    # Step 1: Load the resume, which also checks that it is this user's. This has
    # to come before the cache, or a cached report would be returned to anyone.
    resume_text = await resume_service.get_resume_text(resume_id, current_user["id"])

    # Step 2: Check if we already analyzed this resume recently
    cache_key = f"analysis:{resume_id}"
    cached_report = await cache_service.get_json(cache_key)
    if cached_report is not None:
        return cached_report

    # Step 3: Run heuristic analysis (fast, no AI cost)
    report = analysis_service.analyze_resume(resume_text).model_dump()

    # Step 4: Cache the result for 30 minutes
    await cache_service.set_json(cache_key, report, ttl_seconds=1800)

    return report
