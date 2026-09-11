"""Resume management API endpoints.

REST API DESIGN:
----------------
These endpoints follow REST conventions:

    POST   /resumes/upload          → Create a new resume (upload)
    GET    /resumes                  → List all user's resumes
    GET    /resumes/{resume_id}      → Get a specific resume
    DELETE /resumes/{resume_id}      → Delete a specific resume

WHY REST MATTERS:
REST is a convention, not a framework. It means:
- Resources are nouns (resumes, users) not verbs (getResume, deleteResume)
- HTTP methods indicate the action (GET=read, POST=create, DELETE=remove)
- URLs are predictable and hierarchical

This matters for your internship because every backend job expects you
to design RESTful APIs. Interviewers will ask about REST vs GraphQL,
idempotency, and status code choices.

DEPENDENCY INJECTION:
---------------------
Notice how every endpoint receives its dependencies through FastAPI's
Depends() system. This is DEPENDENCY INJECTION — the framework provides
the objects the function needs, rather than the function creating them.

Benefits:
1. Testability: Swap real services for mocks in tests
2. Decoupling: Endpoints don't know how services are created
3. Consistency: Same service instance configuration everywhere
"""

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.core.dependencies import get_current_user
from app.schemas.resume import ResumeMetadata, ResumeUploadResponse
from app.services.resume_service import ResumeService, get_resume_service

router = APIRouter(prefix="/resumes")


@router.post("/upload", response_model=ResumeUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
    resume_service: ResumeService = Depends(get_resume_service),
) -> dict:
    """Upload a PDF or DOCX resume.

    The file is parsed immediately, and the extracted text is stored in MongoDB.
    Supported formats: .pdf, .docx

    STATUS CODE 201:
    We return 201 (Created) instead of 200 (OK) because a new resource
    was created. This is a REST convention — POST requests that create
    resources should return 201.
    """
    resume = await resume_service.store_resume(current_user["id"], file)
    return {"message": "Resume uploaded successfully", "resume": resume}


@router.get("", response_model=list[ResumeMetadata])
async def list_resumes(
    current_user: dict = Depends(get_current_user),
    resume_service: ResumeService = Depends(get_resume_service),
) -> list[dict]:
    """List all resumes uploaded by the authenticated user.

    Returns metadata only (no full text) for performance.
    Sorted by most recent first.

    WHY NO PAGINATION (for now):
    A typical user has 1-10 resumes, so pagination isn't needed yet.
    In production with millions of users, you'd add cursor-based pagination:
        GET /resumes?cursor=abc&limit=20
    """
    return await resume_service.list_resumes(current_user["id"])


@router.get("/{resume_id}", response_model=ResumeMetadata)
async def get_resume(
    resume_id: str,
    current_user: dict = Depends(get_current_user),
    resume_service: ResumeService = Depends(get_resume_service),
) -> dict:
    """Get metadata for a specific resume.

    PATH PARAMETERS:
    The {resume_id} in the URL is a PATH PARAMETER. FastAPI automatically
    extracts it and passes it to the function. It also appears in the
    Swagger docs as a required field.
    """
    resume = await resume_service.get_resume(resume_id)
    # Authorization: verify the resume belongs to the current user
    if resume["user_id"] != current_user["id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to access this resume",
        )
    return resume


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_resume(
    resume_id: str,
    current_user: dict = Depends(get_current_user),
    resume_service: ResumeService = Depends(get_resume_service),
) -> None:
    """Delete a resume by ID.

    STATUS CODE 204:
    We return 204 (No Content) instead of 200 because the resource was
    deleted — there's nothing to return in the body. This is a REST
    convention for successful DELETE operations.

    IDEMPOTENCY:
    DELETE is idempotent — calling it twice on the same resource should
    produce the same result (the resource is gone). We return 404 on the
    second call because the resource no longer exists.
    """
    deleted = await resume_service.delete_resume(resume_id, current_user["id"])
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found or you don't have permission to delete it",
        )
