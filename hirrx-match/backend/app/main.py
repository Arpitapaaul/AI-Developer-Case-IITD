
from email.mime import text
import json
from pathlib import Path
from typing import List

import uuid

import re
from pypdf import PdfReader
from docx import Document

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.app.services.resume_matcher.matcher import match_resume_to_job

from backend.app.services.resume_matcher.matcher import (
    match_resume_to_job,
    rank_candidates,
    calculate_group_selection_rates,
)

def numeric_guard(answer: str, source_text: str) -> str:
    """Block numeric claims that are not supported by source documents."""

    def extract_numbers(text: str) -> set:
        values = re.findall(
            r"₹?\s*\d[\d,]*(?:\.\d+)?%?",
            text
        )
        return {
            value.replace("₹", "").replace(",", "").replace("%", "").strip()
            for value in values
        }

    answer_numbers = extract_numbers(answer)
    source_numbers = extract_numbers(source_text)

    unsupported = answer_numbers - source_numbers

    if unsupported:
        return (
            "I cannot verify the numeric details from the "
            "provided documents."
        )

    return answer

# --------------------------------------------------
# PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = BASE_DIR / "data"
SYNTHETIC_DIR = DATA_DIR / "synthetic"
UPLOAD_DIR = DATA_DIR / "uploads"

JOBS_FILE = SYNTHETIC_DIR / "jobs.json"
RESUMES_FILE = SYNTHETIC_DIR / "resumes.json"
DOCUMENTS_DIR = DATA_DIR / "documents"
UPLOADED_RESUMES_FILE = DOCUMENTS_DIR / "uploaded_resumes.json"

DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# JSON HELPERS
# --------------------------------------------------

def read_json(file_path: Path):
    if not file_path.exists():
        return []

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def write_json(file_path: Path, data):
    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)



# --------------------------------------------------
# RESUME TEXT EXTRACTION
# --------------------------------------------------

def extract_resume_text(file_path: Path) -> str:
    extension = file_path.suffix.lower()

    if extension == ".pdf":
        reader = PdfReader(str(file_path))
        text = "\n".join(
            page.extract_text() or ""
            for page in reader.pages
        )
        return text

    elif extension == ".docx":
        document = Document(str(file_path))
        text = "\n".join(
            paragraph.text
            for paragraph in document.paragraphs
        )
        return text

    else:
        raise ValueError("Unsupported resume format")
    


def extract_candidate_details(text: str) -> dict:
    lines = [line.strip() for line in text.splitlines() if line.strip()]

    # Extract candidate name
    name = lines[0] if lines else "Unknown Candidate"

    # Skills identification
    skill_keywords = [
        "MBBS", "MD", "MS", "DNB",
        "General Medicine", "Internal Medicine",
        "Patient Diagnosis", "Clinical Examination",
        "Patient Care", "Medical Records",
        "Cardiology", "ECG", "Echocardiography",
        "Pediatrics", "Child Healthcare", "Vaccination",
        "Dermatology", "Skin Diagnosis",
        "Neurology", "Neurological Examination",
        "Brain Disorders", "Clinical Diagnosis",
        "Surgery", "Emergency Medicine",
        "Treatment Planning", "Patient Counseling"
    ]

    text_lower = text.lower()

    skills = [
        skill for skill in skill_keywords
        if skill.lower() in text_lower
    ]

    # Extract professional experience
    experience_years = 0.0

    experience_match = re.search(
        r"(\d+(?:\.\d+)?)\s*\+?\s*"
        r"(years?|yrs?|months?|mos?)"
        r"\s*(?:of\s+)?(?:clinical\s+|professional\s+|work\s+|total\s+)?experience",
        text_lower
    )

    if experience_match:
        value = float(experience_match.group(1))
        unit = experience_match.group(2)

        if unit.startswith(("month", "mo")):
            experience_years = value / 12
        else:
            experience_years = value

    # Extract internship experience separately
    internship_years = 0.0

    internship_match = re.search(
        r"(\d+(?:\.\d+)?)\s*"
        r"(years?|yrs?|months?|mos?)"
        r"\s*(?:of\s+)?internship",
        text_lower
    )

    if internship_match:
        value = float(internship_match.group(1))
        unit = internship_match.group(2)

        if unit.startswith(("month", "mo")):
            internship_years = value / 12
        else:
            internship_years = value

    # Extract education
    education = ""

    education_patterns = [
        (r"\bbachelor\s+of\s+medicine\s+and\s+bachelor\s+of\s+surgery\b", "MBBS"),
        (r"\bmbbs\b", "MBBS"),
        (r"\bdoctor\s+of\s+medicine\b", "MD"),
        (r"\bmd\b", "MD"),
        (r"\bmaster\s+of\s+surgery\b", "MS"),
        (r"\bdnb\b", "DNB"),
        (r"\bbachelor\s+of\s+dental\s+surgery\b", "BDS"),
        (r"\bbds\b", "BDS"),
    ]

    for pattern, qualification in education_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            education = qualification
            break

    # Extract preferred medical job roles
    role_keywords = [
        "General Physician",
        "Medical Officer",
        "General Medicine Specialist",
        "Internal Medicine Specialist",
        "Cardiologist",
        "Pediatrician",
        "Dermatologist",
        "Neurologist",
        "Surgeon",
        "Emergency Medicine Physician",
        "Resident Doctor",
        "Consultant Physician",
        "Gynecologist",
        "Radiologist",
        "Anesthesiologist"
    ]

    preferred_roles = [
        role for role in role_keywords
        if role.lower() in text_lower
    ]

    return {
        "name": name,
        "skills": skills,
        "experience_years": experience_years,
        "education": education,
        "preferred_roles": preferred_roles
    }

# --------------------------------------------------
# REQUEST MODELS
# --------------------------------------------------

class JobCreate(BaseModel):
    title: str
    skills: List[str]
    experience_years: float = 0
    education: str = ""


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------
app = FastAPI(
    title="Hirrx Match API",
    description="AI-powered Resume Matching and Fair Recruitment API",
    version="1.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
@app.get("/")
def home():
    return {
        "message": "Welcome to Hirrx Match API",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}


# --------------------------------------------------
# JOB APIs
# --------------------------------------------------

@app.get("/jobs")
def get_jobs():
    return read_json(JOBS_FILE)


@app.post("/jobs")
def create_job(job: JobCreate):
    jobs = read_json(JOBS_FILE)

    job_number = len(jobs) + 1
    new_job = {
        "job_id": f"JOB{job_number:03d}",
        "title": job.title,
        "skills": job.skills,
        "experience_years": job.experience_years,
        "education": job.education,
    }

    jobs.append(new_job)
    write_json(JOBS_FILE, jobs)

    return {
        "message": "Job created successfully",
        "job": new_job
    }


# --------------------------------------------------
# RESUME APIs
# --------------------------------------------------

@app.get("/resumes")
def get_resumes():
    return read_json(RESUMES_FILE)



@app.post("/upload-resume")
async def upload_resume(file: UploadFile = File(...)):
    allowed_extensions = {".pdf", ".docx"}
    extension = Path(file.filename or "").suffix.lower()

    if extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and DOCX files are allowed"
        )

    content = await file.read()

    if not content:
        raise HTTPException(status_code=400, detail="File is empty")

    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Maximum file size is 10 MB")

    candidate_id = f"R{uuid.uuid4().hex[:8].upper()}"
    safe_filename = f"{candidate_id}{extension}"
    file_path = UPLOAD_DIR / safe_filename

    try:
        file_path.write_bytes(content)

        resume_text = extract_resume_text(file_path)

        if not resume_text.strip():
            raise HTTPException(
                status_code=400,
                detail="No readable text found in resume. Scanned PDFs need OCR."
            )

        details = extract_candidate_details(resume_text)

        candidate = {
            "candidate_id": candidate_id,
            "name": details["name"],
            "skills": details["skills"],
            "experience_years": details["experience_years"],
            "education": details["education"],
            "preferred_roles": details["preferred_roles"],
            "gender": "Not specified",
            "maternity_leave": "Not specified"
        }

        resumes = read_json(UPLOADED_RESUMES_FILE)
        resumes.append(candidate)
        write_json(UPLOADED_RESUMES_FILE, resumes)

        return {
            "message": "Resume uploaded and processed successfully",
            "candidate": candidate
        }

    except HTTPException:
        raise

    except Exception as error:
        if file_path.exists():
            file_path.unlink()

        raise HTTPException(
            status_code=500,
            detail=f"Resume processing failed: {str(error)}"
        )


# --------------------------------------------------
# CANDIDATE MATCHING API
# --------------------------------------------------

@app.get("/match/{job_id}")
def match_candidates(job_id: str, top_k: int = 10):

    jobs = read_json(JOBS_FILE)
    resumes = read_json(RESUMES_FILE)

    job = next(
        (item for item in jobs if item["job_id"] == job_id),
        None
    )

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )

    if top_k < 1 or top_k > 100:
        raise HTTPException(
            status_code=400,
            detail="top_k must be between 1 and 100"
        )

    ranked_candidates = rank_candidates(
        resumes,
        job,
        top_k=top_k
    )

    return {
        "job_id": job_id,
        "job_title": job["title"],
        "total_candidates": len(resumes),
        "matched_candidates": len(ranked_candidates),
        "candidates": ranked_candidates
    }
# --------------------------------------------------
# CANDIDATE JOB RECOMMENDATION API
# --------------------------------------------------

@app.get("/recommend-jobs/{candidate_id}")
def recommend_jobs(candidate_id: str, top_k: int = 5):

    jobs = read_json(JOBS_FILE)
    resumes = read_json(RESUMES_FILE)

    candidate = next(
        (item for item in resumes if item["candidate_id"] == candidate_id),
        None
    )

    if candidate is None:
        raise HTTPException(
            status_code=404,
            detail="Candidate not found"
        )

    if top_k < 1 or top_k > 100:
        raise HTTPException(
            status_code=400,
            detail="top_k must be between 1 and 100"
        )

    recommendations = []

    for job in jobs:
        result = match_resume_to_job(candidate, job)
        recommendations.append(result)

    recommendations.sort(
        key=lambda item: item["match_score"],
        reverse=True
    )

    return {
        "candidate_id": candidate_id,
        "candidate_name": candidate["name"],
        "total_jobs": len(jobs),
        "recommended_jobs": recommendations[:top_k]
    }

# --------------------------------------------------
# SINGLE CANDIDATE MATCH API
# --------------------------------------------------

@app.get("/match/{job_id}/{candidate_id}")
def match_single_candidate(job_id: str, candidate_id: str):

    jobs = read_json(JOBS_FILE)
    resumes = read_json(RESUMES_FILE)

    job = next(
        (item for item in jobs if item["job_id"] == job_id),
        None
    )

    resume = next(
        (item for item in resumes
         if item["candidate_id"] == candidate_id),
        None
    )

    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    if resume is None:
        raise HTTPException(status_code=404, detail="Candidate not found")

    return match_resume_to_job(resume, job)


# --------------------------------------------------
# FAIRNESS REPORT API
# --------------------------------------------------

@app.get("/fairness/{job_id}")
def fairness_report(job_id: str, top_k: int = 10):

    jobs = read_json(JOBS_FILE)
    resumes = read_json(RESUMES_FILE)

    job = next(
        (item for item in jobs if item["job_id"] == job_id),
        None
    )

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )

    if top_k < 1 or top_k > 100:
        raise HTTPException(
            status_code=400,
            detail="top_k must be between 1 and 100"
        )

    ranked_candidates = rank_candidates(
        resumes,
        job,
        top_k=top_k
    )

    gender_report = calculate_group_selection_rates(
        resumes,
        ranked_candidates,
        group_attribute="gender"
    )

    maternity_report = calculate_group_selection_rates(
        resumes,
        ranked_candidates,
        group_attribute="maternity_leave"
    )

    return {
        "job_id": job_id,
        "job_title": job["title"],
        "selected_candidates": len(ranked_candidates),
        "fairness_reports": {
            "gender": gender_report,
            "maternity_leave": maternity_report
        }
    }
