
from copy import deepcopy

from backend.app.services.resume_matcher.matcher import (
    match_resume_to_job,
    rank_candidates,
    calculate_group_selection_rates,
)


def test_gender_does_not_affect_match_score():
    resume = {
        "candidate_id": "D001",
        "name": "Doctor A",
        "skills": ["General Medicine", "Patient Care", "Clinical Diagnosis"],
        "experience_years": 3,
        "education": "MBBS",
        "gender": "Male",
        "maternity_leave": False,
    }

    job = {
        "job_id": "JOB001",
        "title": "General Physician",
        "skills": ["General Medicine", "Patient Care", "Clinical Diagnosis"],
        "experience_years": 3,
        "education": "MBBS",
    }

    changed_resume = deepcopy(resume)
    changed_resume["gender"] = "Female"

    original_score = match_resume_to_job(resume, job)["match_score"]
    changed_score = match_resume_to_job(changed_resume, job)["match_score"]

    assert original_score == changed_score


def test_maternity_leave_does_not_affect_match_score():
    resume = {
        "candidate_id": "D002",
        "name": "Doctor B",
        "skills": ["Cardiology", "ECG", "Patient Diagnosis"],
        "experience_years": 4,
        "education": "MBBS",
        "gender": "Female",
        "maternity_leave": False,
    }

    job = {
        "job_id": "JOB002",
        "title": "Cardiologist",
        "skills": ["Cardiology", "ECG", "Patient Diagnosis"],
        "experience_years": 4,
        "education": "MBBS",
    }

    changed_resume = deepcopy(resume)
    changed_resume["maternity_leave"] = True

    original_score = match_resume_to_job(resume, job)["match_score"]
    changed_score = match_resume_to_job(changed_resume, job)["match_score"]

    assert original_score == changed_score


def test_medical_candidates_are_ranked_by_match_score():
    resumes = [
        {
            "candidate_id": "D001",
            "name": "Doctor A",
            "skills": ["General Medicine"],
            "experience_years": 1,
            "education": "MBBS",
        },
        {
            "candidate_id": "D002",
            "name": "Doctor B",
            "skills": [
                "General Medicine",
                "Patient Care",
                "Clinical Diagnosis",
                "Emergency Care",
            ],
            "experience_years": 5,
            "education": "MBBS",
        },
    ]

    job = {
        "job_id": "JOB001",
        "title": "General Physician",
        "skills": [
            "General Medicine",
            "Patient Care",
            "Clinical Diagnosis",
            "Emergency Care",
        ],
        "experience_years": 3,
        "education": "MBBS",
    }

    results = rank_candidates(resumes, job, top_k=2)

    assert len(results) == 2
    assert results[0]["match_score"] >= results[1]["match_score"]


def test_gender_group_selection_rates():
    resumes = [
        {"candidate_id": "D001", "gender": "Male"},
        {"candidate_id": "D002", "gender": "Male"},
        {"candidate_id": "D003", "gender": "Female"},
        {"candidate_id": "D004", "gender": "Female"},
    ]

    ranked_candidates = [
        {"candidate_id": "D001"},
        {"candidate_id": "D003"},
    ]

    result = calculate_group_selection_rates(
        resumes,
        ranked_candidates,
    )

    assert result["Male"]["total_candidates"] == 2
    assert result["Male"]["selected_candidates"] == 1
    assert result["Male"]["selection_rate"] == 50.0

    assert result["Female"]["total_candidates"] == 2
    assert result["Female"]["selected_candidates"] == 1
    assert result["Female"]["selection_rate"] == 50.0
