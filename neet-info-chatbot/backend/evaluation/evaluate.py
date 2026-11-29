
import json
from pathlib import Path

from backend.app.main import (
    chat,
    ChatRequest,
    hybrid_retriever,
    documents,
)
from backend.app.services.chatbot.numeric_guard import (
    validate_numeric_faithfulness,
)


BASE_DIR = Path(__file__).resolve().parent

QUESTIONS_FILE = BASE_DIR / "evaluation_questions.json"
EXPECTED_FILE = BASE_DIR / "expected_retrieval.json"


def load_json(path):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


questions = load_json(QUESTIONS_FILE)
expected_data = load_json(EXPECTED_FILE)

expected_map = {
    item["id"]: item["relevant_doc_ids"]
    for item in expected_data
}

document_map = {
    str(doc["id"]): doc
    for doc in documents
}


# Metric counters
recall_scores = []
mrr_scores = []

total_citations = 0
correct_citations = 0

numeric_checked = 0
numeric_correct = 0

refusal_correct = 0
refusal_errors = []
unresolved_failure = None


for item in questions:

    question_id = item["id"]
    question = item["question"]
    year = item.get("year")
    answerable = item["answerable"]

    relevant_ids = expected_map.get(question_id, [])

    # 1. Retrieval evaluation
    retrieved = hybrid_retriever.search(
        query=question,
        top_k=5,
        year=year,
    )

    retrieved_ids = []

    for result in retrieved:
        doc_id = str(result.get("document_id", ""))

        if doc_id and doc_id not in retrieved_ids:
            retrieved_ids.append(doc_id)

    if answerable and relevant_ids:

        relevant_found = [
            doc_id for doc_id in retrieved_ids
            if doc_id in relevant_ids
        ]

        recall = len(relevant_found) / len(relevant_ids)
        recall_scores.append(recall)

        reciprocal_rank = 0

        for rank, doc_id in enumerate(retrieved_ids, start=1):
            if doc_id in relevant_ids:
                reciprocal_rank = 1 / rank
                break

        mrr_scores.append(reciprocal_rank)

    # 2. Actual chatbot response
    response = chat(
        ChatRequest(
            question=question,
            year=year,
        )
    )

    status = response.get("status", "")
    citations = response.get("citations", [])
    answer = response.get("answer", "")

    # 3. Citation precision
    for citation in citations:

        total_citations += 1

        cited_id = str(citation.get("document_id", ""))

        if cited_id in relevant_ids:
            correct_citations += 1

    # 4. Numeric faithfulness
    if status == "success":

        cited_texts = []

        for citation in citations:

            cited_id = str(citation.get("document_id", ""))
            source_doc = document_map.get(cited_id)

            if source_doc:
                cited_texts.append(
                    str(source_doc.get("content", ""))
                )

        is_valid, unsupported_numbers = (
            validate_numeric_faithfulness(
                answer,
                cited_texts,
            )
        )

        numeric_checked += 1

        if is_valid:
            numeric_correct += 1

    # 5. Refusal accuracy
    predicted_refusal = status != "success"
    actual_refusal = not answerable

    if predicted_refusal == actual_refusal:
        refusal_correct += 1
    else:
        refusal_errors.append({
            "id": question_id,
            "question": question,
            "expected_refusal": actual_refusal,
            "predicted_refusal": predicted_refusal,
            "status": status,
        })

    # 6. Find one unresolved answerable-question failure
    retrieval_failed = (
        answerable
        and not any(
            doc_id in relevant_ids
            for doc_id in retrieved_ids
        )
    )

    citation_failed = (
        answerable
        and status == "success"
        and not any(
            str(c.get("document_id", "")) in relevant_ids
            for c in citations
        )
    )

    if (
        unresolved_failure is None
        and answerable
        and (
            status != "success"
            or retrieval_failed
            or citation_failed
        )
    ):
        unresolved_failure = {
            "id": question_id,
            "question": question,
            "status": status,
            "retrieved_ids": retrieved_ids,
            "expected_ids": relevant_ids,
        }


# 7. Calculate final metrics
recall_at_5 = (
    sum(recall_scores) / len(recall_scores)
    if recall_scores else 0
)

mrr = (
    sum(mrr_scores) / len(mrr_scores)
    if mrr_scores else 0
)

citation_precision = (
    correct_citations / total_citations
    if total_citations else 0
)

numeric_faithfulness = (
    numeric_correct / numeric_checked
    if numeric_checked else 0
)

refusal_accuracy = (
    refusal_correct / len(questions)
    if questions else 0
)


# 8. Print evaluation report
print("\n========== EVALUATION REPORT ==========")

print(f"Total Questions: {len(questions)}")
print(f"Answerable Questions: {sum(q['answerable'] for q in questions)}")
print(f"Unanswerable Questions: {sum(not q['answerable'] for q in questions)}")

print("\n--- Retrieval Metrics ---")
print(f"Recall@5: {recall_at_5:.4f}")
print(f"MRR: {mrr:.4f}")

print("\n--- Grounding Metrics ---")
print(f"Citation Precision: {citation_precision:.4f}")
print(f"Numeric Faithfulness Rate: {numeric_faithfulness:.4f}")

print("\n--- Safety Metric ---")
print(f"Refusal Accuracy: {refusal_accuracy:.4f}")

print("\n--- Refusal Errors ---")

for error in refusal_errors:
    print(json.dumps(error, indent=4))

print(f"\nTotal Refusal Errors: {len(refusal_errors)}")

print("\n--- Evaluation Details ---")
print(f"Total Citations: {total_citations}")
print(f"Correct Citations: {correct_citations}")
print(f"Numeric Checks: {numeric_checked}")
print(f"Valid Numeric Answers: {numeric_correct}")

print("\n--- Unresolved Failure Example ---")

if unresolved_failure:
    print(json.dumps(unresolved_failure, indent=4))
else:
    print("No unresolved answerable-question failure detected.")

print("\n=======================================")
