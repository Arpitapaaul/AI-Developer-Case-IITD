
import numpy as np

from backend.app.services.rag.embeddings import (
    generate_embeddings,
    generate_query_embedding,
)


class DenseRetriever:
    """Semantic search using multilingual dense embeddings."""

    def __init__(self, chunks: list[dict]):
        if not chunks:
            raise ValueError("Chunks cannot be empty.")

        self.chunks = chunks

        texts = [
            chunk["content"]
            for chunk in chunks
        ]

        self.embeddings = generate_embeddings(texts)

    def search(
        self,
        query: str,
        top_k: int = 5,
        year: str | None = None,
    ) -> list[dict]:
        """Find semantically similar document chunks."""

        if top_k <= 0 or not query.strip():
            return []

        query_vector = generate_query_embedding(query)

        # Embeddings are normalized, so dot product = cosine similarity
        scores = np.dot(self.embeddings, query_vector)

        results = []

        for index, score in enumerate(scores):
            chunk = self.chunks[index]

            if year is not None and str(chunk["year"]) != str(year):
                continue

            results.append({
                **chunk,
                "dense_score": float(score),
            })

        results.sort(
            key=lambda item: item["dense_score"],
            reverse=True,
        )

        return results[:top_k]
