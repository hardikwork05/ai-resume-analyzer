import asyncio

from app.ai.openai_client import get_openai_client
from app.vectorstore.faiss_store import get_vector_store


class EmbeddingService:
    """Generate and store embeddings for semantic search."""

    async def embed_resume(self, text: str) -> int:
        openai_client = get_openai_client()
        embedding = await openai_client.generate_embedding(text)
        return get_vector_store().add_embedding(embedding)


def embed_resume_sync(text: str) -> int:
    """Synchronous helper used by Celery workers."""
    return asyncio.run(EmbeddingService().embed_resume(text))


def get_embedding_service() -> EmbeddingService:
    return EmbeddingService()
