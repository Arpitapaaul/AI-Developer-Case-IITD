
import json
import re
from pathlib import Path

from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity


# ==========================================
# 1. PATH CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

DATA_FILES = [
    "fee_documents.json",
    "bond_rules.json",
    "noise_documents.json"
]

# Search common locations in the project
DOCS_DIRS = [
    BASE_DIR / "docs",
    BASE_DIR.parent / "docs",
    BASE_DIR.parent.parent / "docs",
    BASE_DIR.parent / "data" / "synthetic",
    BASE_DIR.parent.parent / "data" / "synthetic"
]

MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


# ==========================================
# 2. TEXT TOKENIZATION
# ==========================================

def tokenize(text: str) -> list[str]:
    """Tokenize English, Hindi, Bengali and other Unicode text."""

    return re.findall(
        r"\w+",
        str(text).lower(),
        flags=re.UNICODE
    )


# ==========================================
# 3. DOCUMENT LOADING
# ==========================================

def find_document_file(filename: str):
    """Find a JSON file in the supported project directories."""

    for directory in DOCS_DIRS:
        file_path = directory / filename

        if file_path.exists():
            return file_path

    return None


def get_document_session(document: dict) -> str:
    """Support both 'session' and 'year' metadata fields."""

    return str(
        document.get("session")
        or document.get("year")
        or ""
    ).strip()


def load_documents() -> list[dict]:
    """Load documents from JSON files."""

    documents = []

    for filename in DATA_FILES:

        file_path = find_document_file(filename)

        if file_path is None:
            print(f"Warning: {filename} not found.")
            continue

        try:
            with open(file_path, "r", encoding="utf-8") as file:
                data = json.load(file)

            if isinstance(data, list):
                documents.extend(data)
                print(f"Loaded {filename}: {len(data)} documents")

            else:
                print(f"Warning: {filename} does not contain a JSON list.")

        except (json.JSONDecodeError, OSError) as error:
            print(f"Error loading {filename}: {error}")

    return documents


# ==========================================
# 4. HYBRID RETRIEVER
# ==========================================

class HybridRetriever:

    def __init__(self):

        self.documents = load_documents()

        if not self.documents:
            searched_paths = "\n".join(
                str(directory) for directory in DOCS_DIRS
            )

            raise ValueError(
                "No documents found. Checked these folders:\n"
                + searched_paths
            )

        print("\nLoading multilingual embedding model...")

        self.model = SentenceTransformer(MODEL_NAME)

        self.texts = [
            " ".join([
                str(document.get("college", "")),
                get_document_session(document),
                str(document.get("type", "")),
                str(document.get("title", "")),
                str(document.get("content", ""))
            ])
            for document in self.documents
        ]

        # BM25 keyword index
        self.tokenized_texts = [
            tokenize(text) for text in self.texts
        ]

        self.bm25 = BM25Okapi(self.tokenized_texts)

        # Dense multilingual embeddings
        print("Creating document embeddings...")

        self.embeddings = self.model.encode(
            self.texts,
            convert_to_numpy=True,
            normalize_embeddings=True
        )

        print(
            f"\nSuccessfully loaded {len(self.documents)} documents."
        )

    # ======================================
    # 5. RECIPROCAL RANK FUSION
    # ======================================

    @staticmethod
    def reciprocal_rank_fusion(
        bm25_ranking: list[int],
        dense_ranking: list[int],
        rrf_k: int = 60
    ) -> dict:
        """Combine BM25 and dense rankings using RRF."""

        rrf_scores = {}

        for ranking in [bm25_ranking, dense_ranking]:

            for rank, index in enumerate(ranking, start=1):

                rrf_scores[index] = (
                    rrf_scores.get(index, 0)
                    + 1.0 / (rrf_k + rank)
                )

        return rrf_scores

    # ======================================
    # 6. DOCUMENT RETRIEVAL
    # ======================================

    def retrieve(
        self,
        query: str,
        session: str | None = None,
        college: str | None = None,
        doc_type: str | None = None,
        top_k: int = 5
    ) -> list[dict]:

        if not query or not query.strip():
            return []

        if top_k <= 0:
            return []

        # Apply metadata filters first
        candidate_indices = []

        for index, document in enumerate(self.documents):

            document_session = get_document_session(document)

            document_college = str(
                document.get("college", "")
            ).strip().lower()

            document_type = str(
                document.get("type", "")
            ).strip().lower()

            if session and document_session != session.strip():
                continue

            if college and document_college != college.strip().lower():
                continue

            if doc_type and document_type != doc_type.strip().lower():
                continue

            candidate_indices.append(index)

        if not candidate_indices:
            return []

        # ----------------------------------
        # BM25 Retrieval
        # ----------------------------------

        query_tokens = tokenize(query)

        bm25_scores = self.bm25.get_scores(query_tokens)

        bm25_ranking = sorted(
            candidate_indices,
            key=lambda index: bm25_scores[index],
            reverse=True
        )

        # ----------------------------------
        # Dense Multilingual Retrieval
        # ----------------------------------

        query_embedding = self.model.encode(
            [query],
            convert_to_numpy=True,
            normalize_embeddings=True
        )

        dense_scores = cosine_similarity(
            query_embedding,
            self.embeddings
        )[0]

        dense_ranking = sorted(
            candidate_indices,
            key=lambda index: dense_scores[index],
            reverse=True
        )

        # ----------------------------------
        # Reciprocal Rank Fusion
        # ----------------------------------

        rrf_scores = self.reciprocal_rank_fusion(
            bm25_ranking,
            dense_ranking
        )

        ranked_results = sorted(
            candidate_indices,
            key=lambda index: rrf_scores.get(index, 0),
            reverse=True
        )

        results = []

        for index in ranked_results[:top_k]:

            results.append({
                "document": self.documents[index],
                "score": rrf_scores[index],
                "bm25_score": float(bm25_scores[index]),
                "dense_score": float(dense_scores[index])
            })

        return results


# ==========================================
# 7. TEST RETRIEVER DIRECTLY
# ==========================================

if __name__ == "__main__":

    retriever = HybridRetriever()

    query = input("\nEnter your question: ").strip()

    session = input(
        "Enter session (2025-26 / 2026-27), or Enter to skip: "
    ).strip()

    college = input(
        "Enter college name, or Enter to skip: "
    ).strip()

    doc_type = input(
        "Enter document type (fee_notice / bond_rule), or Enter to skip: "
    ).strip()

    results = retriever.retrieve(
        query=query,
        session=session or None,
        college=college or None,
        doc_type=doc_type or None,
        top_k=5
    )

    print("\n========== RETRIEVED DOCUMENTS ==========\n")

    if not results:
        print("No matching documents found.")

    for result in results:

        document = result["document"]

        print("Document ID:", document.get("id"))
        print("College:", document.get("college"))
        print("Session:", get_document_session(document))
        print("Document Type:", document.get("type"))
        print("RRF Score:", round(result["score"], 5))
        print("BM25 Score:", round(result["bm25_score"], 4))
        print("Dense Score:", round(result["dense_score"], 4))
        print("Content:", document.get("content"))
        print("-" * 60)
