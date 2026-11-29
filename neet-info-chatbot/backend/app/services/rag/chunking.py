
from typing import Any


def chunk_documents(
    documents: list[dict[str, Any]],
    chunk_size: int = 80,
    overlap: int = 15,
) -> list[dict[str, Any]]:
    """
    Split document content into smaller overlapping chunks.
    """

    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(
            "overlap must be non-negative and smaller than chunk_size."
        )

    chunks = []

    for document in documents:
        words = document["content"].split()
        start = 0
        chunk_number = 1

        while start < len(words):
            end = start + chunk_size

            chunk = {
                "chunk_id": f"{document['id']}_CH{chunk_number}",
                "document_id": document["id"],
                "college": document["college"],
                "year": document["year"],
                "type": document["type"],
                "title": document["title"],
                "content": " ".join(words[start:end]),
            }

            chunks.append(chunk)

            if end >= len(words):
                break

            start = end - overlap
            chunk_number += 1

    return chunks
