
import re
from rank_bm25 import BM25Okapi


def tokenize(text: str) -> list[str]:
    """Convert text into lowercase searchable tokens."""
    return re.findall(r"\w+", text.lower())


class BM25Retriever:
    """Keyword-based document retrieval using BM25."""

    def __init__(self, chunks: list[dict]):
        if not chunks:
            raise ValueError("Chunks cannot be empty.")

        self.chunks = chunks

        tokenized_corpus = [
            tokenize(chunk["content"])
            for chunk in chunks
        ]

        self.bm25 = BM25Okapi(tokenized_corpus)

    def search(
        self,
        query: str,
        top_k: int = 5,
        year: str | None = None,
    ) -> list[dict]:
        """Retrieve the most relevant chunks."""

        if top_k <= 0:
            return []

        query_tokens = tokenize(query)

        if not query_tokens:
            return []

        scores = self.bm25.get_scores(query_tokens)

        results = []

        for index, score in enumerate(scores):
            chunk = self.chunks[index]

            # Apply counselling session year filter
            if year is not None and str(chunk["year"]) != str(year):
                continue

            results.append({
                **chunk,
                "bm25_score": float(score),
            })

        results.sort(
            key=lambda item: item["bm25_score"],
            reverse=True,
        )

        return results[:top_k]
