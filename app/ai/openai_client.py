"""OpenAI API client wrapper with retry logic and mock mode.

WHY A WRAPPER:
--------------
We wrap the OpenAI SDK in our own client class for several reasons:

1. CENTRALIZATION: All OpenAI API calls go through one place. If the
   SDK changes (which it does frequently), we update ONE file.

2. RETRY LOGIC: Production API calls fail — rate limits, network
   timeouts, server errors. The tenacity library retries failed calls
   with exponential backoff automatically.

3. MOCK MODE: When developing without an API key (or to save money),
   the client returns realistic-looking mock responses. This lets you
   build and test the entire application without spending API credits.

4. STRUCTURED OUTPUT: OpenAI supports JSON mode, which guarantees the
   response is valid JSON. This is critical when you're parsing the
   response programmatically.

RETRY STRATEGY (Exponential Backoff):
--------------------------------------
- Attempt 1: immediate
- Attempt 2: wait 1 second
- Attempt 3: wait 2 seconds
- Attempt 4: wait 4 seconds (max)

This prevents overwhelming the API during rate limiting while
recovering quickly from transient errors.

REAL-WORLD PARALLEL:
--------------------
Every production system that calls external APIs uses retries. AWS SDKs
have built-in retry logic. Stripe's client library retries on network
errors. Without retries, a single network hiccup causes user-facing errors.
"""

import json
import logging
from typing import Any

from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.core.config import settings

logger = logging.getLogger("app.ai")


# ---------------------------------------------------------------------------
# Mock Responses — used when OPENAI_API_KEY is not set
# ---------------------------------------------------------------------------

_MOCK_ANALYSIS = {
    "overall_score": 72.5,
    "section_scores": {
        "content_quality": 70,
        "structure": 80,
        "skills_presentation": 75,
        "experience_impact": 65,
        "education": 85,
        "projects": 60,
    },
    "strengths": [
        "Clear section organization with standard headers",
        "Technical skills are relevant and up-to-date",
        "Education section includes relevant coursework",
    ],
    "weaknesses": [
        "Work experience bullets lack quantified achievements",
        "Projects section doesn't describe technical challenges solved",
        "No professional summary at the top of the resume",
    ],
    "detailed_feedback": {
        "content": "The resume covers key areas but lacks impact. Bullet points describe responsibilities rather than achievements.",
        "structure": "Good use of standard sections. Consider adding a professional summary for quick scanning.",
        "skills": "Technical skills are listed clearly. Group them by category (languages, frameworks, tools) for better readability.",
        "experience": "Experience descriptions need quantified results. Use the X-Y-Z formula: Accomplished X by doing Y, resulting in Z.",
        "improvements": "Priority 1: Add metrics to experience bullets. Priority 2: Add a professional summary. Priority 3: Expand project descriptions.",
    },
    "recommendations": [
        "Add a 2-3 sentence professional summary highlighting your strongest qualifications",
        "Quantify achievements: 'Improved API response time by 40%' instead of 'Improved API performance'",
        "Add links to GitHub projects and live demos",
        "Include relevant certifications or online course completions",
    ],
}

_MOCK_ATS = {
    "ats_score": 68,
    "issues": [
        {
            "severity": "critical",
            "category": "structure",
            "issue": "No professional summary section detected",
            "fix": "Add a 'Summary' or 'Professional Summary' section at the top with 2-3 sentences",
        },
        {
            "severity": "warning",
            "category": "keywords",
            "issue": "Limited use of industry-standard keywords",
            "fix": "Mirror keywords from target job descriptions throughout your resume",
        },
        {
            "severity": "info",
            "category": "formatting",
            "issue": "Consider using a single-column layout for maximum ATS compatibility",
            "fix": "Avoid tables, columns, and text boxes that may confuse ATS parsers",
        },
    ],
    "keyword_suggestions": [
        {
            "keyword": "CI/CD",
            "reason": "Mentioned in 85% of backend engineering job descriptions",
            "where_to_add": "Skills section or Experience bullets",
        },
        {
            "keyword": "Agile",
            "reason": "Expected methodology keyword for most tech roles",
            "where_to_add": "Experience section describing team workflows",
        },
    ],
    "formatting_recommendations": [
        "Use standard section headers: Summary, Experience, Education, Skills, Projects",
        "Keep resume to 1 page for entry-level, 2 pages for senior roles",
        "Use a clean, single-column format without graphics or icons",
    ],
    "optimized_sections": {
        "summary": "Results-driven software engineer with experience in Python, FastAPI, and cloud services. Passionate about building scalable backend systems and AI-powered applications.",
        "skills_format": "Languages: Python, JavaScript, SQL | Frameworks: FastAPI, React, Django | Tools: Docker, Git, AWS | Databases: MongoDB, PostgreSQL",
    },
}

_MOCK_SKILL_EXTRACTION = {
    "technical_skills": ["Python", "FastAPI", "MongoDB", "Docker"],
    "soft_skills": ["Communication", "Problem-solving"],
    "certifications": [],
    "tools_and_platforms": ["Git", "VS Code"],
    "experience_requirements": [],
}

_MOCK_JOB_MATCH = {
    "match_percentage": 65.0,
    "matched_skills": ["Python", "FastAPI", "MongoDB"],
    "missing_skills": ["Kubernetes", "AWS", "Terraform"],
    "partial_matches": [
        {
            "resume_skill": "Docker",
            "job_requirement": "Container orchestration",
            "match_quality": "partial",
        }
    ],
    "recommendations": [
        "Add Kubernetes experience through a personal project or certification",
        "Highlight any cloud platform experience (AWS, GCP, Azure)",
        "Add CI/CD pipeline experience to your resume",
    ],
    "summary": "Good foundational match with core Python and API skills. Missing cloud infrastructure and orchestration skills that are critical for this role.",
}

_MOCK_CHAT = "Based on your resume, I can see you have strong Python and FastAPI skills. For an AI Backend Internship, I'd recommend: (1) Build a project that uses OpenAI or LangChain — this shows practical AI engineering skills. (2) Add Docker and cloud deployment experience. (3) Contribute to an open-source AI/ML project to demonstrate collaboration skills. Your current projects show good problem-solving ability, but adding quantified metrics would make them more impactful."


def _is_mock_mode() -> bool:
    """Check if we should use mock responses (no API key configured)."""
    return not settings.openai_api_key or settings.openai_api_key.strip() == ""


class OpenAIClient:
    """Thin wrapper so the rest of the app never talks to the SDK directly.

    DESIGN PATTERN — FACADE:
    This is the Facade pattern. It provides a simple interface to a complex
    subsystem (the OpenAI SDK). The rest of the application calls methods
    like generate_analysis() without knowing about API tokens, retry logic,
    JSON parsing, or error handling.
    """

    def __init__(self) -> None:
        if not _is_mock_mode():
            self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        else:
            self.client = None
            logger.warning(
                "OpenAI API key not configured — running in MOCK MODE. "
                "AI features will return placeholder responses."
            )

    @retry(
        stop=stop_after_attempt(4),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        retry=retry_if_exception_type(Exception),
        reraise=True,
    )
    async def generate_chat_completion(
        self,
        system_prompt: str,
        user_prompt: str,
        json_mode: bool = False,
    ) -> str:
        """Send a chat completion request to OpenAI.

        Args:
            system_prompt: The system message setting the AI's persona
            user_prompt: The user's actual query with context
            json_mode: If True, force the response to be valid JSON

        Returns:
            The AI's response as a string

        RETRY DECORATOR EXPLAINED:
        @retry tells tenacity to re-call this function if it raises an
        exception. The parameters control:
        - stop_after_attempt(4): Give up after 4 tries
        - wait_exponential: Wait 1s, 2s, 4s between retries
        - retry_if_exception_type: Only retry on Exception (not KeyboardInterrupt)
        - reraise=True: If all retries fail, raise the original error
        """
        if _is_mock_mode():
            return _MOCK_CHAT

        response_format = {"type": "json_object"} if json_mode else None

        response = await self.client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format=response_format,
            temperature=0.3,  # Lower = more deterministic, higher = more creative
        )
        return response.choices[0].message.content or ""

    async def generate_structured_output(
        self,
        system_prompt: str,
        user_prompt: str,
        mock_response: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Generate a structured JSON response from OpenAI.

        This method forces JSON mode and parses the response into a dict.
        If parsing fails, it returns the mock response as a fallback.

        WHY JSON MODE:
        Without JSON mode, the AI might wrap the JSON in markdown code
        fences (```json ... ```) or add explanatory text before/after.
        JSON mode guarantees the entire response is valid JSON.
        """
        if _is_mock_mode():
            return mock_response or {}

        raw_response = await self.generate_chat_completion(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            json_mode=True,
        )

        try:
            return json.loads(raw_response)
        except json.JSONDecodeError:
            logger.warning("Failed to parse AI response as JSON, using fallback")
            return mock_response or {"error": "Failed to parse AI response"}

    @retry(
        stop=stop_after_attempt(4),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        retry=retry_if_exception_type(Exception),
        reraise=True,
    )
    async def generate_embedding(self, text: str) -> list[float]:
        """Generate an embedding vector for the given text.

        WHAT IS AN EMBEDDING:
        An embedding converts text into a list of numbers (a vector).
        Similar texts produce similar vectors. "Python developer" and
        "Python engineer" will have very similar embeddings, even though
        the words are different.

        The embedding model (text-embedding-3-small) outputs 1536
        dimensions — each number captures one aspect of the text's meaning.

        WHY THIS MATTERS:
        Embeddings enable SEMANTIC SEARCH — finding content by meaning,
        not just keyword matching. This is how modern search engines,
        recommendation systems, and RAG chatbots work.
        """
        if _is_mock_mode():
            # Return a deterministic mock embedding based on text length
            import numpy as np
            rng = np.random.default_rng(seed=len(text))
            mock_embedding = rng.standard_normal(1536).tolist()
            return mock_embedding

        response = await self.client.embeddings.create(
            model=settings.openai_embedding_model,
            input=text,
        )
        return list(response.data[0].embedding)


def get_openai_client() -> OpenAIClient:
    """Factory function for dependency injection."""
    return OpenAIClient()
