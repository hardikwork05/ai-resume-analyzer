from pathlib import Path

import faiss
import numpy as np

from app.core.config import settings


class FaissVectorStore:
    """Store and search resume embeddings outside MongoDB.

    FAISS is used for fast nearest-neighbor search over vectors, which is what semantic retrieval needs.
    MongoDB is better for transactional documents and metadata, but it is not optimized for dense vector search.
    """

    def __init__(self, dimension: int = 1536) -> None:
        self.dimension = dimension
        self.index_path = Path(settings.faiss_index_path)
        self.index = self._load_or_create_index()

    def _load_or_create_index(self) -> faiss.Index:
        if self.index_path.exists():
            return faiss.read_index(str(self.index_path))
        return faiss.IndexFlatIP(self.dimension)

    def add_embedding(self, embedding: list[float]) -> int:
        vector = np.array([embedding], dtype=np.float32)
        faiss.normalize_L2(vector)
        self.index.add(vector)
        self._persist()
        return self.index.ntotal - 1

    def search(self, query_embedding: list[float], top_k: int = 5) -> list[tuple[int, float]]:
        vector = np.array([query_embedding], dtype=np.float32)
        faiss.normalize_L2(vector)
        scores, indices = self.index.search(vector, top_k)
        return [(int(index), float(score)) for index, score in zip(indices[0], scores[0]) if index != -1]

    def _persist(self) -> None:
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.index, str(self.index_path))


def get_vector_store() -> FaissVectorStore:
    return FaissVectorStore()
