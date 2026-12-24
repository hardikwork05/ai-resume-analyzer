"""Resume upload, retrieval, listing, and deletion service.

WHY SERVICE LAYER:
------------------
The service layer is the BRAIN of the application. It contains all business
logic — validation, authorization, data transformation, and database
operations.

Routes (in app/api/) are THIN — they parse HTTP requests and call services.
Services are THICK — they do the actual work.

This separation matters because:
1. Services are testable WITHOUT HTTP (just call the method directly)
2. Multiple routes can reuse the same service logic
3. Celery tasks can call services too (no HTTP overhead)
4. If you switch from FastAPI to Django, services stay the same

AUTHORIZATION CHECK:
--------------------
Notice how delete_resume() verifies that the resume belongs to the
requesting user. This is AUTHORIZATION (who can do what), not
AUTHENTICATION (who are you). Authentication happens in the JWT
middleware. Authorization happens in services.

In real-world systems, authorization is often the most bug-prone area.
A common vulnerability is IDOR (Insecure Direct Object Reference) —
where user A can access user B's data by guessing the ID.
"""

from datetime import datetime, timezone

from bson import ObjectId
from fastapi import HTTPException, UploadFile, status

from app.db.mongodb import get_mongo_db
from app.utils.file_parsers import extract_text_from_upload, validate_resume_filename


def _serialize_resume(document: dict) -> dict:
    """Convert a MongoDB resume document into an API-safe dictionary.

    MongoDB uses _id (ObjectId) internally, but our API uses id (string).
    This helper handles that conversion consistently.
    """
    return {
        "id": str(document["_id"]),
        "user_id": str(document["user_id"]),
        "filename": document["filename"],
        "content_type": document["content_type"],
        "text_length": document["text_length"],
        "created_at": document["created_at"],
    }


class ResumeService:
    """Upload and persistence logic for resume files.

    SINGLE RESPONSIBILITY PRINCIPLE:
    This service ONLY handles resume CRUD operations. Analysis, matching,
    and embedding generation are in separate services. This makes each
    service focused, testable, and independently changeable.
    """

    def __init__(self) -> None:
        self.collection = get_mongo_db()["resumes"]

    # ----- CREATE ----- #

    async def store_resume(self, user_id: str, file: UploadFile) -> dict:
        """Upload and store a resume file.

        Flow:
        1. Validate the file extension (only PDF and DOCX allowed)
        2. Read the raw bytes from the upload
        3. Extract plain text using the appropriate parser
        4. Store metadata + text in MongoDB
        5. Return the metadata (without the full text, for a lightweight response)

        WHY STORE TEXT IN MONGODB:
        We extract text at upload time (not at analysis time) because:
        - Text extraction is deterministic — same file always gives same text
        - Multiple features need the text (analysis, matching, embeddings, chatbot)
        - Extracting once and storing avoids redundant computation
        """
        validate_resume_filename(file.filename or "")
        file_bytes = await file.read()
        text = await extract_text_from_upload(file.filename or "resume", file_bytes)
        now = datetime.now(timezone.utc)

        try:
            user_object_id = ObjectId(user_id)
        except Exception as exc:  # noqa: BLE001
            raise ValueError("Invalid user id") from exc

        document = {
            "user_id": user_object_id,
            "filename": file.filename,
            "content_type": file.content_type or "application/octet-stream",
            "text": text,
            "text_length": len(text),
            "created_at": now,
        }
        result = await self.collection.insert_one(document)
        return {
            "id": str(result.inserted_id),
            "user_id": str(user_object_id),
            "filename": file.filename,
            "content_type": document["content_type"],
            "text_length": document["text_length"],
            "created_at": now,
        }

    # ----- READ ----- #

    async def _find_owned(self, resume_id: str, user_id: str, projection: dict | None = None) -> dict:
        """Load a resume, but only if it belongs to this user.

        Every read goes through here, so an endpoint cannot forget the check.
        Someone else's resume and a missing one give the same 404, which keeps
        the response from confirming that a guessed id exists.
        """
        try:
            query = {"_id": ObjectId(resume_id), "user_id": ObjectId(user_id)}
        except Exception as exc:  # noqa: BLE001
            raise ValueError("Invalid resume id") from exc

        document = await self.collection.find_one(query, projection)
        if document is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")
        return document

    async def get_resume_text(self, resume_id: str, user_id: str) -> str:
        """Retrieve the extracted text of one of this user's resumes.

        Used by analysis, matching and chat to get the resume content without
        re-parsing the original file.
        """
        document = await self._find_owned(resume_id, user_id, {"text": 1})
        return document["text"]

    async def get_resume(self, resume_id: str, user_id: str) -> dict:
        """Retrieve the metadata of one of this user's resumes.

        We exclude the 'text' field to keep responses lightweight.
        """
        return _serialize_resume(await self._find_owned(resume_id, user_id, {"text": 0}))

    # ----- LIST ----- #

    async def list_resumes(self, user_id: str) -> list[dict]:
        """List all resumes uploaded by a specific user.

        WHY PROJECTION:
        We use projection ({"text": 0}) to exclude the full resume text
        from the query results. Resume text can be thousands of characters,
        and listing endpoints should be fast and lightweight.

        This is a common MongoDB optimization — only fetch the fields you need.

        WHY SORT:
        Newest first (descending created_at) because users typically want
        to see their most recent upload at the top.
        """
        try:
            user_object_id = ObjectId(user_id)
        except Exception as exc:  # noqa: BLE001
            raise ValueError("Invalid user id") from exc

        cursor = self.collection.find(
            {"user_id": user_object_id},  # Filter: only this user's resumes
            {"text": 0},                   # Projection: exclude text field
        ).sort("created_at", -1)           # Sort: newest first

        resumes = []
        async for document in cursor:
            resumes.append(_serialize_resume(document))
        return resumes

    # ----- DELETE ----- #

    async def delete_resume(self, resume_id: str, user_id: str) -> bool:
        """Delete a resume, with authorization check.

        SECURITY: We filter by BOTH _id AND user_id. This prevents
        IDOR attacks where user A tries to delete user B's resume
        by guessing the resume ID.

        Without the user_id check:
            DELETE /resumes/abc123  → deletes ANY user's resume (VULNERABLE)

        With the user_id check:
            DELETE /resumes/abc123  → only deletes if abc123 belongs to you (SAFE)

        Returns True if a document was deleted, False if not found.
        """
        try:
            mongo_id = ObjectId(resume_id)
            user_object_id = ObjectId(user_id)
        except Exception as exc:  # noqa: BLE001
            raise ValueError("Invalid id") from exc

        result = await self.collection.delete_one({
            "_id": mongo_id,
            "user_id": user_object_id,
        })
        return result.deleted_count > 0


def get_resume_service() -> ResumeService:
    """Dependency factory for FastAPI's dependency injection.

    WHY A FACTORY FUNCTION:
    FastAPI's Depends() system calls this function for each request.
    Using a factory (instead of a global instance) means:
    - Each request gets a fresh service instance
    - Easy to swap for a mock in tests
    - No shared mutable state between requests
    """
    return ResumeService()
