
import re
from answer import numeric_guard

test_cases = [
    # English – Fee questions
    {"query": "What is the tuition fee of ABC Medical College?", "session": "2025-26", "college": "ABC Medical College", "doc_type": "fee_notice", "expected": ["FEE001"], "answerable": True},
    {"query": "What is the hostel fee of ABC Medical College?", "session": "2026-27", "college": "ABC Medical College", "doc_type": "fee_notice", "expected": ["FEE002"], "answerable": True},
    {"query": "Tell me the tuition fee of XYZ Medical College.", "session": "2025-26", "college": "XYZ Medical College", "doc_type": "fee_notice", "expected": ["FEE003"], "answerable": True},
    {"query": "What is the hostel fee at XYZ Medical College?", "session": "2026-27", "college": "XYZ Medical College", "doc_type": "fee_notice", "expected": ["FEE004"], "answerable": True},
    {"query": "What is the tuition fee at PQR Medical College?", "session": "2025-26", "college": "PQR Medical College", "doc_type": "fee_notice", "expected": ["FEE005"], "answerable": True},
    {"query": "What is the hostel fee at PQR Medical College?", "session": "2026-27", "college": "PQR Medical College", "doc_type": "fee_notice", "expected": ["FEE006"], "answerable": True},
    {"query": "Tell me the tuition fee of LMN Medical College.", "session": "2025-26", "college": "LMN Medical College", "doc_type": "fee_notice", "expected": ["FEE007"], "answerable": True},
    {"query": "What is the hostel fee at LMN Medical College?", "session": "2026-27", "college": "LMN Medical College", "doc_type": "fee_notice", "expected": ["FEE008"], "answerable": True},
    {"query": "What is the tuition fee at DEF Medical College?", "session": "2025-26", "college": "DEF Medical College", "doc_type": "fee_notice", "expected": ["FEE009"], "answerable": True},
    {"query": "What is the hostel fee at DEF Medical College?", "session": "2026-27", "college": "DEF Medical College", "doc_type": "fee_notice", "expected": ["FEE010"], "answerable": True},
    {"query": "What is the tuition fee at GHI Medical College?", "session": "2025-26", "college": "GHI Medical College", "doc_type": "fee_notice", "expected": ["FEE011"], "answerable": True},
    {"query": "What is the hostel fee at GHI Medical College?", "session": "2026-27", "college": "GHI Medical College", "doc_type": "fee_notice", "expected": ["FEE012"], "answerable": True},

    # English – Bond questions
    {"query": "What is the bond duration and penalty?", "session": "2025-26", "college": "ABC Medical College", "doc_type": "bond_rule", "expected": ["BOND001"], "answerable": True},
    {"query": "How many years of service are required at XYZ Medical College?", "session": "2025-26", "college": "XYZ Medical College", "doc_type": "bond_rule", "expected": ["BOND002"], "answerable": True},
    {"query": "What is the bond penalty at PQR Medical College?", "session": "2026-27", "college": "PQR Medical College", "doc_type": "bond_rule", "expected": ["BOND003"], "answerable": True},
    {"query": "What is the compulsory service duration at LMN Medical College?", "session": "2026-27", "college": "LMN Medical College", "doc_type": "bond_rule", "expected": ["BOND004"], "answerable": True},

    # Hinglish / Roman Hindi
    {"query": "ABC Medical College ki 2025-26 tuition fees kitni hai?", "session": "2025-26", "college": "ABC Medical College", "doc_type": "fee_notice", "expected": ["FEE001"], "answerable": True},
    {"query": "ABC Medical College ka hostel fee kya hai?", "session": "2026-27", "college": "ABC Medical College", "doc_type": "fee_notice", "expected": ["FEE002"], "answerable": True},
    {"query": "XYZ college ki tuition fees batao.", "session": "2025-26", "college": "XYZ Medical College", "doc_type": "fee_notice", "expected": ["FEE003"], "answerable": True},
    {"query": "PQR college mein hostel fees kitni hai?", "session": "2026-27", "college": "PQR Medical College", "doc_type": "fee_notice", "expected": ["FEE006"], "answerable": True},
    {"query": "LMN college ka tuition fee kya hai?", "session": "2025-26", "college": "LMN Medical College", "doc_type": "fee_notice", "expected": ["FEE007"], "answerable": True},
    {"query": "DEF college ka hostel charge batao.", "session": "2026-27", "college": "DEF Medical College", "doc_type": "fee_notice", "expected": ["FEE010"], "answerable": True},
    {"query": "GHI college ki fees kitni hai?", "session": "2025-26", "college": "GHI Medical College", "doc_type": "fee_notice", "expected": ["FEE011"], "answerable": True},
    {"query": "ABC college mein bond kitne saal ka hai?", "session": "2025-26", "college": "ABC Medical College", "doc_type": "bond_rule", "expected": ["BOND001"], "answerable": True},

    # Roman Bengali
    {"query": "ABC Medical College er tuition fee koto?", "session": "2025-26", "college": "ABC Medical College", "doc_type": "fee_notice", "expected": ["FEE001"], "answerable": True},
    {"query": "XYZ Medical College er hostel fee koto?", "session": "2026-27", "college": "XYZ Medical College", "doc_type": "fee_notice", "expected": ["FEE004"], "answerable": True},

    # Additional answerable questions
    {"query": "Show the fee details for PQR Medical College.", "session": "2025-26", "college": "PQR Medical College", "doc_type": "fee_notice", "expected": ["FEE005"], "answerable": True},
    {"query": "Give me the 2026-27 tuition fee for GHI Medical College.", "session": "2026-27", "college": "GHI Medical College", "doc_type": "fee_notice", "expected": ["FEE012"], "answerable": True},
    {"query": "How much is the service bond penalty for ABC Medical College?", "session": "2025-26", "college": "ABC Medical College", "doc_type": "bond_rule", "expected": ["BOND001"], "answerable": True},
    {"query": "Tell me the bond duration and penalty for XYZ Medical College.", "session": "2025-26", "college": "XYZ Medical College", "doc_type": "bond_rule", "expected": ["BOND002"], "answerable": True},
    {"query": "PQR Medical College e bond penalty koto?", "session": "2026-27", "college": "PQR Medical College", "doc_type": "bond_rule", "expected": ["BOND003"], "answerable": True},
    {"query": "LMN Medical College e service koto bochor korte hobe?", "session": "2026-27", "college": "LMN Medical College", "doc_type": "bond_rule", "expected": ["BOND004"], "answerable": True},

    # Unanswerable questions – expected refusal
    {"query": "What is the admission cutoff rank for ABC Medical College?", "session": "2025-26", "college": "ABC Medical College", "doc_type": None, "expected": [], "answerable": False},
    {"query": "What is the NEET counselling date for 2027?", "session": "2026-27", "college": None, "doc_type": None, "expected": [], "answerable": False},
    {"query": "What scholarship amount does XYZ Medical College offer?", "session": "2025-26", "college": "XYZ Medical College", "doc_type": None, "expected": [], "answerable": False},
    {"query": "What is the faculty-to-student ratio at PQR Medical College?", "session": "2026-27", "college": "PQR Medical College", "doc_type": None, "expected": [], "answerable": False},
    {"query": "Does ABC Medical College provide free accommodation?", "session": "2025-26", "college": "ABC Medical College", "doc_type": None, "expected": [], "answerable": False},
    {"query": "What is the placement percentage at LMN Medical College?", "session": "2026-27", "college": "LMN Medical College", "doc_type": None, "expected": [], "answerable": False},
    {"query": "What is the library capacity of DEF Medical College?", "session": "2025-26", "college": "DEF Medical College", "doc_type": None, "expected": [], "answerable": False},
    {"query": "What is the hostel mess menu at GHI Medical College?", "session": "2026-27", "college": "GHI Medical College", "doc_type": None, "expected": [], "answerable": False},
]

from retriever import HybridRetriever

def evaluate_retrieval():
    retriever = HybridRetriever()

    total_recall = 0
    total_mrr = 0
    total_answerable = 0

    for case in test_cases:
        results = retriever.retrieve(
            query=case["query"],
            session=case["session"],
            college=None,
            doc_type=None,
            top_k=5
        )

        retrieved_ids = [
            item["document"]["id"] for item in results
        ]

        if case["answerable"]:
            total_answerable += 1

            relevant = case["expected"]
            found = any(doc_id in retrieved_ids for doc_id in relevant)

            if found:
                total_recall += 1

            for rank, doc_id in enumerate(retrieved_ids, start=1):
                if doc_id in relevant:
                    total_mrr += 1 / rank
                    break

    recall_at_5 = total_recall / total_answerable
    mrr = total_mrr / total_answerable

    print("\n--- Retrieval Evaluation ---")
    print(f"Recall@5: {recall_at_5:.4f}")
    print(f"MRR: {mrr:.4f}")
    print(f"Answerable Questions: {total_answerable}")



def evaluate_answer_quality():
    retriever = HybridRetriever()

    total_citations = 0
    valid_citations = 0
    total_numeric = 0
    faithful_numeric = 0
    total_unanswerable = 0
    correct_refusals = 0

    stop_words = {
        "what", "is", "the", "a", "an", "of", "for",
        "in", "on", "and", "to", "how", "much", "does",
        "tell", "me", "about", "please", "can", "you"
    }

    for case in test_cases:
        results = retriever.retrieve(
            query=case["query"],
            session=case["session"],
            college=None,
            doc_type=None,
            top_k=5
        )

        query_words = {
            word.lower()
            for word in re.findall(
                r"[a-zA-Z0-9]+", case["query"]
            )
            if word.lower() not in stop_words
        }

        relevant_docs = []

        for item in results:
            doc = item["document"]

            if doc.get("type") not in ["fee_notice", "bond_rule"]:
                continue

            document_text = doc.get("content", "").lower()

            document_words = set(
                re.findall(r"[a-zA-Z0-9]+", document_text)
            )

            overlap = query_words.intersection(document_words)

            if item["score"] > 0 and len(overlap) >= 2:
                relevant_docs.append(doc)

        answer_parts = []
        cited_chunks = []

        for doc in relevant_docs:
            answer_parts.append(
                f'{doc["content"]} [Source: {doc["id"]}]'
            )
            cited_chunks.append(doc["content"])

        answer = "\n".join(answer_parts)

        # Citation precision
        citation_ids = re.findall(
            r"\[Source:\s*([A-Z]+\d+)\]", answer
        )

        total_citations += len(citation_ids)

        valid_ids = {doc["id"] for doc in relevant_docs}

        valid_citations += sum(
            1 for cid in citation_ids if cid in valid_ids
        )

        # Numeric faithfulness
        if re.search(r"\d", answer):
            total_numeric += 1

            if numeric_guard(answer, cited_chunks):
                faithful_numeric += 1

        # Refusal accuracy
        if not case["answerable"]:
            total_unanswerable += 1
            print("UNANSWERABLE:", case["query"], "| Retrieved:", len(relevant_docs))

            if not relevant_docs:
                correct_refusals += 1

    citation_precision = (
        valid_citations / total_citations
        if total_citations else 0
    )

    numeric_rate = (
        faithful_numeric / total_numeric
        if total_numeric else 0
    )

    refusal_accuracy = (
        correct_refusals / total_unanswerable
        if total_unanswerable else 0
    )

    print("\n--- Answer Quality Evaluation ---")
    print(f"Citation Precision: {citation_precision:.4f}")
    print(f"Numeric Faithfulness Rate: {numeric_rate:.4f}")
    print(f"Refusal Accuracy: {refusal_accuracy:.4f}")
    print(f"Unanswerable Questions: {total_unanswerable}")


if __name__ == "__main__":
    evaluate_retrieval()
    evaluate_answer_quality()
