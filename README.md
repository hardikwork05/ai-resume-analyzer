# AI Resume Analyzer

Applicant tracking systems parse your resume, score it, and reject it without a
word. This reads the same document the same way and shows you the result.

![Job match](docs/screenshots/job-match.png)

Paste a job description and it names the skills that job asks for and your resume
does not mention. Matching is deterministic against an 80-entry vocabulary, so the
gap list is reproducible rather than whatever a model felt like returning.

![Hero](docs/screenshots/hero.png)

## Run it

```bash
# API  (needs MongoDB on :27017; Redis is optional and degrades cleanly)
python -m venv .venv && .venv/Scripts/activate
pip install -r requirements.txt
uvicorn app.main:app --port 8020

# UI (second terminal)
cd frontend && npm install && npm run dev
```

Then open http://localhost:5180. `OPENAI_API_KEY` is only needed for the career
chat; scoring and matching are deterministic and run without it.

```bash
pytest -q     # 19 tests
```

## What it does

1. **Parse** — pulls text out of a PDF or DOCX
2. **Score** — structure, skills, experience, education, projects and parsability
3. **Flag** — formatting problems that cost you before a human reads it: no email, no numbers, no links, wrong length
4. **Compare** — against a pasted job description, naming the skills you are missing
5. **Advise** — which gap to close first, and what to move off the first page

## How it is built

[ARCHITECTURE.md](ARCHITECTURE.md) walks the request path, the three decisions
worth defending, and a table of the bugs this codebase had and what fixed them.

## Architecture & Components

The codebase is organized logically, separating concerns layer by layer:

### 1. Application Core & Entry Point
- **`app/main.py`**: The application factory, managing lifespan events (DB connections), CORS, and logging middleware.
- **`app/core/`**: Configuration (`config.py`), security/JWT primitives (`security.py`), global exception handling (`error_handlers.py`), and FastAPI dependencies (`dependencies.py`).

### 2. API Layer (Routing)
- **`app/api/v1/router.py`**: Central router.
- **`app/api/v1/endpoints/`**:
  - `auth.py`, `users.py`: Authentication and user profile management.
  - `resumes.py`, `analysis.py`, `matching.py`: Resume uploads, AI extraction, and ATS matching logic.
  - `chat.py`: Career assistant RAG chatbot endpoints.
  - `health.py`: Liveness and readiness probes.

### 3. Business Logic (Services Layer)
- **`app/services/`**: Isolates business logic from HTTP mechanics. Contains services for authentication (`auth_service.py`), resume handling (`resume_service.py`), AI interactions (`analysis_service.py`), and ATS matching (`matching_service.py`).

### 4. Data Layer (Models & Schemas)
- **`app/models/`**: Database documents (e.g., MongoDB/Beanie schemas for `user.py`, `resume.py`).
- **`app/schemas/`**: Pydantic models for strict request validation and response serialization.

### 5. Infrastructure & Integration Layer
- **`app/db/`**: Connection pools for MongoDB and Redis.
- **`app/ai/`**: OpenAI API wrappers (`openai_client.py`) and LangChain templates (`prompts.py`).
- **`app/vectorstore/`**: FAISS-based local vector store (`faiss_store.py`) for semantic search/RAG.
- **`app/cache/`**: Redis caching wrappers (`service.py`).

### 6. Background Processing
- **`app/workers/`**: Celery tasks and app configuration (`celery_app.py`, `tasks.py`) to handle heavy AI processing asynchronously.

### 7. Utilities
- **`app/utils/`**: PDF/DOCX parsing (`file_parsers.py`), regex/NLP helpers (`text_analysis.py`), and serialization tools.

## Getting Started

### Prerequisites
- Docker & Docker Compose
- Python 3.11+ (if running locally without Docker)
- An OpenAI API Key

### Local Setup (Using Docker)
1. Clone the repository.
2. Copy the example env file: `cp .env.example .env` and fill in your details (especially `OPENAI_API_KEY`).
3. Build and run containers:
   ```bash
   docker-compose up --build
   ```
4. Access the API at `http://localhost:8000` and the automatic Swagger documentation at `http://localhost:8000/docs`.

### Local Setup (Without Docker)
1. Set up a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Start the application:
   ```bash
   uvicorn app.main:app --reload
   ```

## Contributing
See [CONTRIBUTING.md](CONTRIBUTING.md) for details on code standards and testing.

## License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
