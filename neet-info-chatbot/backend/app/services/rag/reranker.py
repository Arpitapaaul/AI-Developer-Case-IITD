
from sentence_transformers import CrossEncoder


MODEL_NAME = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"

_model = None


def get_reranker():
    """Load multilingual reranker model only once."""
    global _model

    if _model is None:
        _model = CrossEncoder(
            MODEL_NAME,
            device="cpu"
        )

    return _model


class DocumentReranker:
    """
    Rerank retrieved documents using a multilingual Cross-Encoder.
    Preserves the hybrid retrieval score for additional ranking context.
    """

    def rerank(
        self,
        query: str,
        documents: list[dict],
        top_k: int = 5,
    ) -> list[dict]:

        if not query.strip() or not documents or top_k <= 0:
            return []

        # Step 1: Keep only documents with valid content
        valid_documents = [
            doc for doc in documents
            if str(doc.get("content", "")).strip()
        ]

        if not valid_documents:
            return []

        # Step 2: Prepare query-document pairs
        pairs = [
            [
                query,
                str(document.get("title", "")) + " " +
                str(document.get("content", ""))
            ]
            for document in valid_documents
        ]

        # Step 3: Load multilingual Cross-Encoder
        model = get_reranker()

        # Step 4: Predict relevance scores
        scores = model.predict(
            pairs,
            batch_size=16,
            show_progress_bar=False
        )

        # Step 5: Attach scores
        ranked_documents = []

        for document, score in zip(valid_documents, scores):

            ranked_documents.append({
                **document,
                "rerank_score": float(score)
            })

        # Step 6: Sort by Cross-Encoder relevance.
        # Hybrid score is used as a tie-breaker.
        ranked_documents.sort(
            key=lambda item: (
                item["rerank_score"],
                item.get("final_score", item.get("rrf_score", 0.0))
            ),
            reverse=True
        )

        # Step 7: Return top relevant documents
        return ranked_documents[:top_k]
