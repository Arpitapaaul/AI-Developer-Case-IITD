
from typing import Any


# --------------------------------------------------
# NORMALIZE SKILLS
# --------------------------------------------------

def normalize_skills(skills: list[str]) -> set[str]:
    """Normalize skills for case-insensitive comparison."""

    return {
        str(skill).strip().lower()
        for skill in skills
        if str(skill).strip()
    }


# --------------------------------------------------
# CALCULATE SKILL SCORE
# --------------------------------------------------

def calculate_skill_score(
    resume_skills: list[str],
    required_skills: list[str]
) -> tuple[float, list[str], list[str]]:
    """Calculate skill match percentage and identify missing skills."""

    resume_set = normalize_skills(resume_skills)
    required_set = normalize_skills(required_skills)

    if not required_set:
        return 0.0, [], []

    matched = sorted(resume_set & required_set)
    missing = sorted(required_set - resume_set)

    score = (len(matched) / len(required_set)) * 100

    return round(score, 2), matched, missing


# --------------------------------------------------
# CALCULATE EXPERIENCE SCORE
# --------------------------------------------------

def calculate_experience_score(
    experience_years: float,
    minimum_experience: float
) -> float:
    """Calculate experience score against job requirements."""

    experience_years = max(float(experience_years), 0.0)
    minimum_experience = max(float(minimum_experience), 0.0)

    if minimum_experience == 0:
        return 100.0

    score = (experience_years / minimum_experience) * 100

    return round(min(score, 100.0), 2)


# --------------------------------------------------
# CALCULATE EDUCATION SCORE
# --------------------------------------------------

def calculate_education_score(
    resume_education: str,
    preferred_education: str
) -> float:
    """Compare candidate education with the job requirement."""

    def normalize_education(education: str) -> str:
        education = education.strip().lower()

        if "mbbs" in education:
            return "mbbs"

        if education in ["md", "doctor of medicine"]:
            return "md"

        if education in ["ms", "master of surgery"]:
            return "ms"

        if "dnb" in education:
            return "dnb"

        if "bds" in education:
            return "bds"

        return education

    if not preferred_education:
        return 100.0

    resume_education = normalize_education(resume_education)
    preferred_education = normalize_education(preferred_education)

    if resume_education == preferred_education:
        return 100.0

    return 0.0


# --------------------------------------------------
# MATCH RESUME TO JOB
# --------------------------------------------------

def match_resume_to_job(
    resume: dict[str, Any],
    job: dict[str, Any]
) -> dict[str, Any]:
    """
    Match a resume against a job using explainable scoring.

    Weightage:
    Skills: 70%
    Experience: 20%
    Education: 10%

    Gender and maternity leave are excluded from scoring.
    """

    required_skills = job.get(
        "required_skills",
        job.get("skills", [])
    )

    minimum_experience = float(
        job.get(
            "min_experience",
            job.get("experience_years", 0)
        )
    )

    preferred_education = str(
        job.get(
            "preferred_education",
            job.get("education", "")
        )
    )

    # Skill matching
    skill_score, matched_skills, missing_skills = calculate_skill_score(
        resume.get("skills", []),
        required_skills
    )

    # Experience matching
    experience_score = calculate_experience_score(
        float(resume.get("experience_years", 0)),
        minimum_experience
    )

    # Education matching
    education_score = calculate_education_score(
        str(resume.get("education", "")),
        preferred_education
    )

    # Weighted final score
    final_score = (
        skill_score * 0.70
        + experience_score * 0.20
        + education_score * 0.10
    )

    total_required_skills = len(normalize_skills(required_skills))

    # Candidate explanation
    explanation = (
        f"Skills: matched {len(matched_skills)} out of "
        f"{total_required_skills} required skills. "
        f"Matched skills: {', '.join(matched_skills) or 'None'}.\n"
        f"Experience score: {experience_score}%; "
        f"Education score: {education_score}%."
    )

    return {
        "candidate_id": resume.get("candidate_id", "unknown"),
        "candidate_name": resume.get("name", "Unknown"),
        "job_id": job.get("job_id", "unknown"),
        "job_title": job.get("title", "Unknown"),

        "match_score": round(final_score, 2),

        "matched_skills": matched_skills,
        "missing_skills": missing_skills,

        "skill_score": round(skill_score, 2),
        "experience_score": round(experience_score, 2),
        "education_score": round(education_score, 2),

        "explanation": explanation
    }


# --------------------------------------------------
# RANK CANDIDATES
# --------------------------------------------------

def rank_candidates(
    resumes: list[dict[str, Any]],
    job: dict[str, Any],
    top_k: int = 10
) -> list[dict[str, Any]]:
    """Rank candidates by their job match score."""

    if top_k <= 0:
        return []

    results = [
        match_resume_to_job(resume, job)
        for resume in resumes
    ]

    results.sort(
        key=lambda item: item["match_score"],
        reverse=True
    )

    return results[:top_k]


# --------------------------------------------------
# CALCULATE GROUP SELECTION RATES
# --------------------------------------------------

def calculate_group_selection_rates(
    resumes: list[dict[str, Any]],
    ranked_candidates: list[dict[str, Any]],
    group_attribute: str = "gender"
) -> dict[str, dict[str, float | int]]:
    """Compare selection rates across candidate groups."""

    selected_ids = {
        candidate["candidate_id"]
        for candidate in ranked_candidates
    }

    group_results = {}

    for resume in resumes:
        group = resume.get(group_attribute, "Unknown")

        if group not in group_results:
            group_results[group] = {
                "total_candidates": 0,
                "selected_candidates": 0,
                "selection_rate": 0.0
            }

        group_results[group]["total_candidates"] += 1

        if resume.get("candidate_id") in selected_ids:
            group_results[group]["selected_candidates"] += 1

    for data in group_results.values():
        total = data["total_candidates"]

        data["selection_rate"] = round(
            data["selected_candidates"] / total * 100,
            2
        ) if total else 0.0

    return group_results
