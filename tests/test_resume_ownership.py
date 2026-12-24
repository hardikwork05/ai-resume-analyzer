"""One user must never be able to read another user's resume by its id.

These go through the real routes and the real ResumeService, with an in-memory
collection in place of MongoDB, so they run without any services started.
"""

from datetime import datetime, timezone

import pytest
from bson import ObjectId
from fastapi import Header
from fastapi.testclient import TestClient
from langchain_core.language_models import FakeListChatModel
from langchain_core.prompts import ChatPromptTemplate

from app.cache.service import get_cache_service
from app.core.dependencies import get_current_user
from app.main import create_app
from app.services.career_service import CareerAssistantService, get_career_assistant_service
from app.services.resume_service import ResumeService, get_resume_service

OWNER = str(ObjectId())
STRANGER = str(ObjectId())
RESUME_ID = str(ObjectId())


class FakeCollection:
    def __init__(self, documents: list[dict]) -> None:
        self.documents = documents

    async def find_one(self, query: dict, projection: dict | None = None) -> dict | None:
        return next((d for d in self.documents if all(d.get(k) == v for k, v in query.items())), None)


class FakeCache:
    def __init__(self) -> None:
        self.data: dict = {}

    async def get_json(self, key: str):
        return self.data.get(key)

    async def set_json(self, key: str, value, ttl_seconds: int = 0) -> None:
        self.data[key] = value


@pytest.fixture()
def api() -> TestClient:
    service = ResumeService.__new__(ResumeService)
    service.collection = FakeCollection(
        [
            {
                "_id": ObjectId(RESUME_ID),
                "user_id": ObjectId(OWNER),
                "filename": "cv.pdf",
                "content_type": "application/pdf",
                "text": "Skills: Python, FastAPI. Experience: built APIs. Education: B.Tech.",
                "text_length": 68,
                "created_at": datetime.now(timezone.utc),
            }
        ]
    )
    career = CareerAssistantService.__new__(CareerAssistantService)
    career.resume_service = service
    career.model = FakeListChatModel(responses=["Lead with your API work."])
    career.prompt = ChatPromptTemplate.from_messages([("human", "{resume_context} {question}")])
    cache = FakeCache()

    async def user_from_header(x_user: str = Header()) -> dict:
        return {"id": x_user}

    app = create_app()
    app.dependency_overrides = {
        get_current_user: user_from_header,
        get_resume_service: lambda: service,
        get_career_assistant_service: lambda: career,
        get_cache_service: lambda: cache,
    }
    return TestClient(app)  # not entered, so startup does not look for MongoDB


def call(api: TestClient, route: str, user: str, resume_id: str = RESUME_ID):
    headers = {"x-user": user}
    if route == "metadata":
        return api.get(f"/api/v1/resumes/{resume_id}", headers=headers)
    if route == "analysis":
        return api.get(f"/api/v1/analysis/resume/{resume_id}", headers=headers)
    if route == "matching":
        body = {"job_description": "We need a Python and FastAPI engineer to build and run our APIs."}
        return api.post(f"/api/v1/matching/resume/{resume_id}", json=body, headers=headers)
    body = {"question": "What should I lead with?", "resume_id": resume_id}
    return api.post("/api/v1/chat/career", json=body, headers=headers)


ROUTES = ["metadata", "analysis", "matching", "chat"]


@pytest.mark.parametrize("route", ROUTES)
def test_the_owner_can_use_their_resume(api, route):
    assert call(api, route, OWNER).status_code == 200


@pytest.mark.parametrize("route", ROUTES)
def test_another_user_gets_the_same_404_as_for_a_missing_resume(api, route):
    someone_elses = call(api, route, STRANGER)
    missing = call(api, route, STRANGER, resume_id=str(ObjectId()))
    assert someone_elses.status_code == missing.status_code == 404
    assert someone_elses.json() == missing.json()


def test_a_cached_report_is_not_served_to_another_user(api):
    assert call(api, "analysis", OWNER).status_code == 200  # fills the cache
    assert call(api, "analysis", STRANGER).status_code == 404
