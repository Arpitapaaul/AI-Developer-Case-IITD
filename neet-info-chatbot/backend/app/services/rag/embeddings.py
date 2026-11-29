
from sentence_transformers import SentenceTransformer
import numpy as np


MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

_model = None


def get_model() -> SentenceTransformer:
    """Load the embedding model once and reuse it."""
    global _model

    if _model is None:
        _model = SentenceTransformer(MODEL_NAME)

    return _model


def generate_embeddings(
    texts: list[str],
) -> np.ndarray:
    """Convert text into dense numerical vectors."""

    if not texts:
        return np.empty((0, 384), dtype=np.float32)

    model = get_model()

    embeddings = model.encode(
        texts,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=True,
    )

    return embeddings


def generate_query_embedding(query: str) -> np.ndarray:
    """Generate an embedding for a user query."""

    return generate_embeddings([query])[0]
