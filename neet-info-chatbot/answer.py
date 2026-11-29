
import re
from functools import lru_cache

import torch
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

from retriever import HybridRetriever


# ==========================================
# 1. RETRIEVER (LOAD ONLY ONCE)
# ==========================================

@lru_cache(maxsize=1)
def get_retriever():
    return HybridRetriever()


# ==========================================
# 2. UNICODE-AWARE TOKENIZATION
# ==========================================

def tokenize(text: str) -> set[str]:
    return {
        word.lower()
        for word in re.findall(r"\w+", text, flags=re.UNICODE)
    }


# ==========================================
# 3. AUTOMATIC LANGUAGE DETECTION
# ==========================================

def detect_language(question: str) -> str:

    # Bengali script
    if re.search(r"[\u0980-\u09FF]", question):
        return "bengali"

    # Hindi / Devanagari script
    if re.search(r"[\u0900-\u097F]", question):
        return "hindi"

    q = question.lower()
    words = set(re.findall(r"[a-z]+", q))

    # Roman Bengali
    bengali_words = {
        "ki", "koto", "kivabe", "keno",
        "hobe", "ache", "amar", "tomar",
        "ebong", "korbo", "lagbe", "bolo",
        "kemon", "kothay", "theke"
    }

    if words.intersection(bengali_words):
        return "bengali"

    # Roman Hindi / Hinglish
    hindi_words = {
        "hai", "hain", "kya", "kitna", "kitni",
        "kaise", "kab", "kaha", "mujhe", "mera",
        "meri", "liye", "batao", "chahiye",
        "kitne", "karo", "hoga", "ka", "ke",
        "ko", "mein", "aur", "fees"
    }

    if words.intersection(hindi_words):
        return "hindi"

    return "english"


# ==========================================
# 4. LOCAL TRANSLATION MODEL
# ==========================================

translation_models = {}

TRANSLATION_MODEL_NAMES = {
    "bengali": "Helsinki-NLP/opus-mt-en-bn",
    "hindi": "Helsinki-NLP/opus-mt-en-hi"
}


def get_translation_model(language: str):

    model_name = TRANSLATION_MODEL_NAMES.get(language)

    if not model_name:
        return None

    if model_name not in translation_models:

        print(f"Loading local {language} translation model...")

        tokenizer = AutoTokenizer.from_pretrained(
            model_name,
            use_fast=True
        )

        model = AutoModelForSeq2SeqLM.from_pretrained(
            model_name
        )

        model.eval()

        translation_models[model_name] = (
            tokenizer,
            model
        )

    return translation_models[model_name]


def translate_answer(answer: str, language: str) -> str:

    if language == "english":
        return answer

    try:
        model_data = get_translation_model(language)

        if model_data is None:
            return answer

        tokenizer, model = model_data

        # Protect citations, currency and numeric values.
        protected_pattern = (
            r"\[Source:\s*[A-Z]+\d+\]"
            r"|(?:₹|Rs\.?)\s*[\d,]+(?:\.\d+)?"
            r"|\b\d[\d,]*(?:\.\d+)?\b"
        )

        parts = re.split(
            f"({protected_pattern})",
            answer,
            flags=re.IGNORECASE
        )

        translated_parts = []

        for part in parts:

            if not part:
                continue

            # Preserve source IDs and numbers.
            if re.fullmatch(
                protected_pattern,
                part,
                flags=re.IGNORECASE
            ):
                translated_parts.append(part)
                continue

            if not part.strip():
                translated_parts.append(part)
                continue

            inputs = tokenizer(
                part,
                return_tensors="pt",
                truncation=True,
                max_length=512
            )

            with torch.no_grad():

                output = model.generate(
                    **inputs,
                    max_length=512
                )

            translated_text = tokenizer.decode(
                output[0],
                skip_special_tokens=True
            ).strip()

            if translated_text:
                translated_parts.append(translated_text)
            else:
                translated_parts.append(part)

        return "".join(translated_parts)

    except Exception as error:

        print("Local translation error:", error)

        # Safe fallback: return original grounded answer.
        return answer


# ==========================================
# 5. NUMERIC GUARD
# ==========================================

def numeric_guard(
    answer: str,
    cited_chunks: list[str]
) -> bool:

    answer_without_citations = re.sub(
        r"\[Source:\s*[A-Z]+\d+\]",
        "",
        answer
    )

    answer_numbers = set(
        re.findall(
            r"\d[\d,]*(?:\.\d+)?",
            answer_without_citations
        )
    )

    source_text = " ".join(cited_chunks)

    source_numbers = set(
        re.findall(
            r"\d[\d,]*(?:\.\d+)?",
            source_text
        )
    )

    return answer_numbers.issubset(source_numbers)


# ==========================================
# 6. GENERATE ANSWER
# ==========================================

def generate_answer(
    query: str,
    session: str | None = None,
    college: str | None = None,
    doc_type: str | None = None
) -> str:

    if not query or not query.strip():
        return "Please enter a valid question."

    language = detect_language(query)

    print("Detected language:", language)

    retriever = get_retriever()

    results = retriever.retrieve(
        query=query,
        session=session,
        college=college,
        doc_type=doc_type,
        top_k=5
    )

    if not results:
        return (
            "Sorry, I could not find verified information "
            "in the available documents."
        )

    # Prepare answer using retrieved source documents.
    answer_parts = []
    cited_chunks = []

    for item in results:

        document = item["document"]

        document_type = str(
            document.get("type", "")
        ).strip().lower()

        if document_type not in [
            "fee_notice",
            "bond_rule"
        ]:
            continue

        content = str(
            document.get("content", "")
        ).strip()

        doc_id = str(
            document.get("id", "")
        ).strip()

        if not content or not doc_id:
            continue

        answer_parts.append(
            f"{content} [Source: {doc_id}]"
        )

        cited_chunks.append(content)

    if not answer_parts:
        return (
            "Sorry, I could not find verified information "
            "in the available documents."
        )

    answer = "\n".join(answer_parts)

    # Verify numbers before translation.
    if not numeric_guard(answer, cited_chunks):

        return (
            "Answer blocked: a number was not found "
            "in the cited sources."
        )

    # Translate answer into detected language.
    translated_answer = translate_answer(
        answer,
        language
    )

    return translated_answer


# ==========================================
# 7. COMMAND LINE TEST
# ==========================================

if __name__ == "__main__":

    question = input(
        "Ask your NEET counselling question: "
    ).strip()

    session = input(
        "Enter session (2025-26 or 2026-27): "
    ).strip()

    college = input(
        "Enter college name (or press Enter to skip): "
    ).strip()

    doc_type = input(
        "Enter document type (fee_notice/bond_rule or press Enter to skip): "
    ).strip()

    response = generate_answer(
        query=question,
        session=session or None,
        college=college or None,
        doc_type=doc_type or None
    )

    print("\nAnswer:")
    print(response)
