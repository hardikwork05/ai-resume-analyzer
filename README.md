# AI Resume Analyzer and Career Assistant

![Python Version](https://img.shields.io/badge/python-3.11%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109%2B-009688)
![MongoDB](https://img.shields.io/badge/MongoDB-Native-47A248)
![Redis](https://img.shields.io/badge/Redis-Cache-DC382D)
![License](https://img.shields.io/badge/License-MIT-green)

A production-style FastAPI backend for AI-powered resume analysis, ATS optimization, semantic job matching, and a career guidance assistant.

This repository is built as a portfolio project showcasing modern, highly scalable Backend Engineering architecture (Domain-Driven Design), containerization, background processing, and integration with Generative AI technologies (LLMs, RAG).

## Screenshots

### Interactive API docs (Swagger UI)

![API docs](docs/screenshots/api-docs.png)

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
