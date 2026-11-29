# Medical Resume Matching System

## Project Overview
A medical recruitment system that matches doctor resumes with medical job descriptions and ranks candidates based on skills, experience, and education.

## Key Features
- Loads synthetic doctor resumes and medical job descriptions.
- Calculates candidate-job matching scores.
- Ranks candidates and provides matching explanations.
- Generates gender-based selection rate reports.
- Checks maternity leave fairness to ensure maternity leave does not reduce matching scores.

## Technology Stack
- **Backend:** Python, FastAPI
- **Frontend:** React, Vite
- **Testing:** Pytest
- **Data:** JSON-based synthetic medical resumes and job descriptions

## Project Structure
- `backend/app/` – Backend application and resume matching logic
- `backend/data/synthetic/` – Synthetic resumes and job descriptions
- `backend/tests/` – Automated tests
- `frontend/` – React frontend

## Setup and Run

Install backend dependencies:

```bash
pip install -r backend/requirements.txt
```

Start the backend from the project root:

```bash
python -m uvicorn backend.app.main:app --reload --port 8000
```

Open API documentation:

`http://127.0.0.1:8000/docs`

Start the frontend in a separate terminal:

```bash
cd frontend
npm install
npm run dev
```

## Run Tests

From the project root:

```bash
python -m pytest backend/tests/test_resume_matcher.py -v
```

## Fairness and Testing
The automated tests verify:
- Gender does not affect matching scores.
- Maternity leave does not affect matching scores.
- Candidates are ranked by matching score.
- Group selection rates are calculated correctly.

**Test Status:** 4 tests passed successfully.