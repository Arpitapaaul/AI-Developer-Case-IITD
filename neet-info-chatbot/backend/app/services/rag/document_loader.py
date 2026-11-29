
import json
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[4]

DOCS_DIR = PROJECT_ROOT / "docs"

DATA_FILES = [
    "fee_documents.json",
    "bond_rules.json",
    "noise_documents.json",
]


def load_documents() -> list[dict[str, Any]]:
    documents = []

    for filename in DATA_FILES:
        file_path = DOCS_DIR / filename

        if not file_path.exists():
            raise FileNotFoundError(
                f"Document file not found: {file_path}"
            )

        with file_path.open("r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data, list):
            raise ValueError(f"{filename} must contain a list.")

        for doc in data:
            doc["year"] = doc.get("year") or doc.get("session", "")
            doc["college"] = doc.get("college", "")
            doc["title"] = doc.get("title") or (
                f"{doc.get('college', 'Unknown')} "
                f"{doc.get('type', 'document')} "
                f"{doc.get('year', '')}"
            )

            required_fields = {
                "id", "college", "year", "type", "title", "content"
            }

            missing = required_fields - doc.keys()

            if missing:
                raise ValueError(
                    f"{doc.get('id', 'UNKNOWN')} missing fields: {missing}"
                )

            documents.append(doc)

        print(f"Loaded {filename}: {len(data)} documents")

    print(f"Total documents loaded: {len(documents)}")
    return documents
