# AI Developer Case Study – Part E

This repository contains two independent AI-based prototypes developed as part of the AI Developer Case Study. Both projects use synthetic datasets and open-source technologies.

## 1. NEET Info Chatbot

An AI-powered information retrieval chatbot designed to answer NEET counselling-related queries using hybrid retrieval.

### Features
- 25+ synthetic documents covering fee notices, bond rules and noise documents.
- Hybrid BM25 and Dense Retrieval with fusion.
- Session-year filtering (2025–26 and 2026–27).
- Document ID citations.
- Numeric faithfulness guard.
- Refusal for unsupported questions.
- Evaluation using 40 test questions, including Roman-script Hindi/Bengali and unanswerable questions.

### Evaluation Results

| Metric | Score |
|---|---:|
| Recall@5 | 1.0000 |
| MRR | 0.9844 |
| Citation Precision | 1.0000 |
| Numeric Faithfulness Rate | 1.0000 |
| Refusal Accuracy | 1.0000 |

### Installation and Execution

Run from the `neet-info-chatbot` directory:

```bash
pip install -r requirements.txt
python -m uvicorn backend.app.main:app --reload --port 8000
```

API Documentation: http://127.0.0.1:8000/docs

Run evaluation separately:

```bash
python evaluation.py
```

## 2. HIRRx Match

An AI-powered healthcare recruitment system that matches doctor profiles with suitable job opportunities and provides candidate rankings.

### Features
- 30 synthetic doctor resumes.
- Job description and candidate matching.
- Candidate ranking with match scores.
- Explanations for candidate rankings.
- Gender-based fairness analysis.
- Maternity-leave fairness analysis.
- Unit tests for matching and fairness logic.

### Installation and Execution

Run from the `hirrx-match` directory:

```bash
pip install -r backend/requirements.txt
python -m uvicorn backend.app.main:app --reload --port 8001
```

API Documentation: http://127.0.0.1:8001/docs

Run unit tests separately:

```bash
python -m pytest backend/tests/test_resume_matcher.py -v
```

**Latest verified test result:** 4 tests passed.

## 3. What Is Real and What Is Stubbed

**Implemented:** Hybrid retrieval, session-year filtering, citations, numeric validation, refusal handling, evaluation metrics, resume matching, candidate ranking, explanations and fairness calculations.

**Synthetic data:** All college fee notices, bond rules, doctor resumes and job descriptions are synthetic datasets created for this assignment.

**Not production-ready:** Live official-source ingestion, production OCR for scanned documents, large-scale multilingual validation, production model serving and complete legal/privacy workflows have not been implemented or verified.

## 4. What I Would Improve With Two More Weeks

**Week 1 – Reliability**
- Add a single-command demo launcher.
- Expand multilingual and unanswerable test cases.
- Add end-to-end testing.
- Improve scanned PDF and table extraction.

**Week 2 – Auditability**
- Add recruiter and counsellor review workflows.
- Improve fairness and privacy testing.
- Add reproducible evaluation reports.
- Prepare deployment and load-testing documentation.

## 5. Repository Structure

```text
AI-Developer-Case-IITD/
│
├── README.md
│
├── neet-info-chatbot/
│   ├── requirements.txt
│   ├── backend/
│   ├── frontend/
│   └── evaluation.py
│
└── hirrx-match/
    ├── backend/
    │   ├── requirements.txt
    │   ├── app/
    │   ├── data/
    │   └── tests/
    └── frontend/
```

## 6. Technologies Used

- Python
- FastAPI
- React
- BM25 and Dense Retrieval
- Natural Language Processing
- Machine Learning
- Pytest

**Note:** Both projects maintain separate dependency files. Install dependencies independently from their respective project directories. The two backend services can run simultaneously on ports 8000 and 8001.