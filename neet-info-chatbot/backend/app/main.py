
import re
from typing import Optional
from pydantic import BaseModel
from fastapi import FastAPI
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
import torch

from fastapi.middleware.cors import CORSMiddleware
from backend.app.services.rag.document_loader import load_documents
from backend.app.services.rag.chunking import chunk_documents
from backend.app.services.rag.hybrid_retriever import HybridRetriever
from backend.app.services.rag.reranker import DocumentReranker
from backend.app.services.chatbot.numeric_guard import (
    validate_numeric_faithfulness
)


app = FastAPI(
    title="NEET.info AI Counselling Assistant",
    description="Source-grounded AI counselling assistant",
    version="2.2.0"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================
# 1. LOAD DOCUMENTS AND INITIALIZE RAG
# ==========================================

documents = load_documents()
chunks = chunk_documents(documents)

hybrid_retriever = HybridRetriever(chunks)
reranker = DocumentReranker()


# ==========================================
# 2. REQUEST MODEL
# ==========================================

class ChatRequest(BaseModel):
    question: str
    year: Optional[str] = None


# ==========================================
# 3. TEXT NORMALIZATION
# ==========================================

def normalize_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return " ".join(text.split())
# ==========================================
# LANGUAGE DETECTION
# ==========================================

def detect_language(question: str) -> str:
    # Bengali script
    if re.search(r"[\u0980-\u09FF]", question):
        return "bengali"

    # Hindi script
    if re.search(r"[\u0900-\u097F]", question):
        return "hindi"

    q = question.lower()

    # Roman Bengali
    bengali_words = [
        "er", "koto", "bochor", "ebong",
        "ki", "kivabe", "keno", "hobe"
    ]

    if any(word in q.split() for word in bengali_words):
        return "bengali"

    # Roman Hindi / Hinglish
    hindi_words = [
        "ka", "ki", "kitna", "kitne",
        "hai", "kya", "kaise", "saal"
    ]

    if any(word in q.split() for word in hindi_words):
        return "hinglish"

    return "english"

# ==========================================
# LOCAL ANSWER TRANSLATION
# ==========================================

import re
import torch
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

translation_models = {}

def translate_answer(answer: str, language: str) -> str:

    model_names = {
        "bengali": "shhossain/opus-mt-en-to-bn",
        "hindi": "Helsinki-NLP/opus-mt-en-hi",
        "hinglish": "Helsinki-NLP/opus-mt-en-hi",
    }

    if language == "english":
        return answer

    try:
        model_name = model_names.get(language)

        if not model_name:
            return answer

        if model_name not in translation_models:
            tokenizer = AutoTokenizer.from_pretrained(model_name)
            model = AutoModelForSeq2SeqLM.from_pretrained(model_name)
            model.eval()
            translation_models[model_name] = (tokenizer, model)

        tokenizer, model = translation_models[model_name]

        def translate_segment(segment):
            if not segment.strip():
                return segment

            inputs = tokenizer(
                segment,
                return_tensors="pt",
                truncation=True,
                max_length=512
            )

            with torch.no_grad():
                translated = model.generate(
                    **inputs,
                    max_new_tokens=512
                )

            return tokenizer.decode(
                translated[0],
                skip_special_tokens=True
            )

        # Preserve dates, years and currency values
        pattern = (
            r"₹\s*[\d,]+(?:\.\d+)?"
            r"|Rs\.?\s*[\d,]+(?:\.\d+)?"
            r"|\b\d{4}-\d{2}\b"
            r"|\b\d[\d,]*(?:\.\d+)?\b"
        )
        
        answer = answer.replace("_", " ").strip()

        parts = re.split(f"({pattern})", answer, flags=re.IGNORECASE)

        translated_parts = []

        for part in parts:
            if not part:
                continue

            if re.fullmatch(pattern, part, flags=re.IGNORECASE):
                translated_parts.append(part)
            else:
                translated_parts.append(translate_segment(part))

        return "".join(translated_parts)

    except Exception as e:
        import traceback
        print("Local translation error:", e)
        traceback.print_exc()
        return answer


# ==========================================
# 4. COLLEGE DETECTION
# ==========================================

def detect_college(question: str) -> Optional[str]:

    normalized_question = normalize_text(question)

    known_colleges = {
        normalize_text(str(doc.get("college", ""))):
        str(doc.get("college", ""))
        for doc in documents
        if doc.get("college")
    }

    for normalized_name in sorted(
        known_colleges,
        key=len,
        reverse=True
    ):
        if (
            normalized_name
            and normalized_name in normalized_question
        ):
            return known_colleges[normalized_name]

    return None


# ==========================================
# 5. TOPIC DETECTION
# ==========================================

def detect_topic(question: str) -> str:

    q = normalize_text(question)

    # Detect hostel fee separately
    hostel_keywords = [
        "hostel fee",
        "hostel fees",
        "hostel charges",
        "hostel cost"
    ]

    if any(keyword in q for keyword in hostel_keywords):
        return "hostel_fee"

    topic_keywords = {
        "bond": [
            "bond",
            "service bond",
            "bond amount",
            "bond penalty",
            "bond period"
        ],

        "fee": [
            "fee",
            "fees",
            "tuition",
            "annual fee",
            "college fee"
        ],

        "seats": [
            "seat",
            "seats",
            "mbbs seat",
            "seat count",
            "total seats",
            "intake capacity"
        ],

        "cutoff": [
            "cutoff",
            "cut off",
            "closing rank",
            "opening rank",
            "neet rank"
        ],
        "verification": [
            "verification",
            "document",
            "documents",
            "identity documents",
            "academic documents",
            "required documents"
        ],
    }

    for topic, keywords in topic_keywords.items():

        if any(keyword in q for keyword in keywords):
            return topic

    return "general"


# ==========================================
# 6. COLLEGE FILTER
# ==========================================

def matches_college(
    document: dict,
    college: Optional[str]
) -> bool:

    if college is None:
        return True

    requested = normalize_text(college)

    document_college = normalize_text(
        str(document.get("college", ""))
    )

    if document_college:
        return document_college == requested

    document_text = normalize_text(
        str(document.get("title", "")) + " " +
        str(document.get("content", ""))
    )

    return requested in document_text


# ==========================================
# 7. TOPIC FILTER
# ==========================================

def matches_topic(document: dict, topic: str) -> bool:

    if topic == "general":
        return True

    content = normalize_text(
        str(document.get("title", "")) + " " +
        str(document.get("content", ""))
    )

    topic_keywords = {
        "bond": [
            "bond"
        ],

        "fee": [
            "fee",
            "fees",
            "tuition",
            "annual fee"
        ],

        "hostel_fee": [
            "hostel fee",
            "hostel fees",
            "hostel charges",
            "hostel cost"
        ],

        "seats": [
            "seat",
            "seats",
            "intake capacity"
        ],
        "verification": [
            "verification",
            "document",
            "documents",
            "identity documents",
            "academic documents",
            "required documents"
        ],

        "cutoff": [
            "cutoff",
            "cut off",
            "closing rank",
            "opening rank"
        ]
    }

    keywords = topic_keywords.get(topic, [])

    return any(
        keyword in content
        for keyword in keywords
    )


# ==========================================
# 8. API HOME
# ==========================================

@app.get("/")
def home():

    return {
        "message": "NEET.info AI Counselling Assistant API is running!",
        "status": "success",
        "version": "2.2.0"
    }


# ==========================================
# 9. HEALTH CHECK
# ==========================================

@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "documents_loaded": len(documents),
        "chunks_created": len(chunks)
    }


# ==========================================
# 10. CHAT ENDPOINT
# ==========================================

@app.post("/chat")
def chat(request: ChatRequest):

    question = request.question.strip()
    language = detect_language(question)
    print("Detected language:", language)

    # Step 1: Validate question

    if not question:

        return {
            "question": question,
            "answer": "Please enter a valid question.",
            "citations": [],
            "status": "invalid_request"
        }

    # Step 2: Detect college and topic

    college = detect_college(question)
    topic = detect_topic(question)

    normalized_question = normalize_text(question)

    if (
        any(
            word in normalized_question
            for word in ["college", "medical college"]
        )
        and college is None
    ):

        return {
            "question": question,
            "answer": (
                "Sorry, I could not find verified information "
                "for this college in the available documents."
            ),
            "citations": [],
            "status": "insufficient_information"
        }

    # Step 3: Hybrid retrieval

    retrieved_docs = hybrid_retriever.search(
        query=question,
        top_k=10,
        year=request.year
    )

    if not retrieved_docs:

        return {
            "question": question,
            "answer": (
                "Sorry, I could not find verified information "
                "about this topic in the available official documents."
            ),
            "citations": [],
            "status": "insufficient_information"
        }

    # Step 4: College and topic filtering

    filtered_docs = [
        doc for doc in retrieved_docs
        if (
            matches_college(doc, college)
            and matches_topic(doc, topic)
        )
    ]

    if not filtered_docs:

        return {
            "question": question,
            "answer": (
                "Sorry, I could not find supporting information "
                "for this college and topic in the available documents."
            ),
            "citations": [],
            "status": "insufficient_information"
        }

    # Step 5: Cross-Encoder reranking

    ranked_docs = reranker.rerank(
        query=question,
        documents=filtered_docs,
        top_k=5
    )

    if not ranked_docs:

        return {
            "question": question,
            "answer": "No relevant supporting document was found.",
            "citations": [],
            "status": "insufficient_information"
        }

    # Step 6: Select best supporting document

    best_document = ranked_docs[0]

    answer = str(
        best_document.get("content", "")
    ).strip()

    if not answer:

        return {
            "question": question,
            "answer": "The retrieved document has no usable content.",
            "citations": [],
            "status": "insufficient_information"
        }

    # Step 7: Numeric faithfulness validation

    cited_text = str(
        best_document.get("content", "")
    )

    is_valid, unsupported_numbers = (
        validate_numeric_faithfulness(
            answer,
            [cited_text]
        )
    )

    if not is_valid:

        return {
            "question": question,
            "answer": (
                "I cannot provide this answer because some "
                "numbers could not be verified from the source."
            ),
            "citations": [],
            "status": "numeric_validation_failed",
            "unsupported_numbers": unsupported_numbers
        }
    answer = translate_answer(answer, language)
    # Step 8: Build citation

    citation = {
        "document_id": best_document.get("document_id", ""),
        "chunk_id": best_document.get("chunk_id", ""),
        "title": best_document.get("title", ""),
        "year": best_document.get("year", ""),
        "college": best_document.get("college", "")
    }

    # Step 9: Return grounded response

    return {
        "question": question,
        "answer": answer,
        "citations": [citation],
        "status": "success"
    }