
from backend.app.services.rag.bm25_retriever import BM25Retriever
from backend.app.services.rag.dense_retriever import DenseRetriever


class HybridRetriever:
    """
    Hybrid retrieval using BM25, dense search and RRF.
    Applies strict topic and academic-year filtering.
    """

    def __init__(self, chunks: list[dict]):
        self.chunks = chunks
        self.bm25 = BM25Retriever(chunks)
        self.dense = DenseRetriever(chunks)

    @staticmethod
    def get_chunk_id(chunk: dict) -> str:
        return str(chunk.get("chunk_id") or chunk.get("document_id") or "")

    @staticmethod
    def get_year(chunk: dict) -> str:
        return str(chunk.get("year", "")).strip()

    @staticmethod
    def get_text(chunk: dict) -> str:
        return (
            str(chunk.get("title", "")) + " " +
            str(chunk.get("content", ""))
        ).lower()

    @staticmethod
    def detect_topic(query: str) -> str:
        query = query.lower()

        bond_keywords = [
            "bond", "service bond", "bond amount",
            "bond penalty", "bond period"
        ]

        fee_keywords = [
            "fee", "fees", "tuition", "hostel", "annual fee"
        ]

        verification_keywords = [
            "verification", "document verification",
            "required documents", "which documents",
            "documents required", "identity documents",
            "academic documents", "verification documents"
        ]

        if any(word in query for word in bond_keywords):
            return "bond"

        if any(word in query for word in fee_keywords):
            return "fee"

        if any(word in query for word in verification_keywords):
            return "verification"

        return "general"

    @staticmethod
    def is_topic_match(chunk: dict, topic: str) -> bool:
        doc_type = str(chunk.get("type", "")).lower()

        # Noise documents should never be used as evidence.
        if doc_type == "noise":
            return False

        allowed_types = {
            "fee": {"fee_notice"},
            "bond": {"bond_rule"},
            "verification": {"counselling_rule"},
        }

        if topic in allowed_types:
            return doc_type in allowed_types[topic]

        return True

    def search(
        self,
        query: str,
        top_k: int = 5,
        year: str | None = None,
        rrf_k: int = 60,
    ) -> list[dict]:

        if top_k <= 0 or not query.strip():
            return []

        topic = self.detect_topic(query)

        candidate_k = max(top_k * 5, 20)

        bm25_results = self.bm25.search(
            query, top_k=candidate_k, year=year
        )

        dense_results = self.dense.search(
            query, top_k=candidate_k, year=year
        )

        # Apply year and topic filters before ranking.
        def valid_document(doc):
            if year and self.get_year(doc) != str(year).strip():
                return False

            return self.is_topic_match(doc, topic)

        bm25_results = [
            doc for doc in bm25_results if valid_document(doc)
        ]

        dense_results = [
            doc for doc in dense_results if valid_document(doc)
        ]

        # Reciprocal Rank Fusion
        fused_scores = {}
        chunk_lookup = {}

        for results in (bm25_results, dense_results):
            for rank, chunk in enumerate(results, start=1):
                chunk_id = self.get_chunk_id(chunk)

                if not chunk_id:
                    continue

                fused_scores[chunk_id] = (
                    fused_scores.get(chunk_id, 0.0)
                    + 1.0 / (rrf_k + rank)
                )

                chunk_lookup[chunk_id] = chunk

        ranked_ids = sorted(
            fused_scores,
            key=lambda cid: fused_scores[cid],
            reverse=True
        )

        return [
            {
                **chunk_lookup[chunk_id],
                "rrf_score": fused_scores[chunk_id],
                "final_score": fused_scores[chunk_id],
            }
            for chunk_id in ranked_ids[:top_k]
        ]
