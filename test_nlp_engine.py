"""
tests/test_nlp_engine.py
White-box unit tests for the NLP engine.
AI-Powered Resume Screening & Job Matching System
GLA University — MCA Semester IV Major Project

Run: python -m pytest tests/ -v
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from nlp_engine import (
    preprocess_text, extract_text_from_pdf, extract_skills,
    get_missing_skills, get_matching_skills, skill_coverage_percent,
    compute_text_similarity, extract_top_keywords, compute_keyword_score,
    compute_content_score, compute_skill_score, compute_experience_score,
    compute_education_score, detect_role, compute_final_score,
    run_full_analysis, generate_suggestions, get_resource_links,
    extract_candidate_info, extract_sections
)

# ─── Fixtures ────────────────────────────────────────────────────────────────

SAMPLE_RESUME = """
John Doe
Email: johndoe@email.com | Phone: +91-9876543210

SKILLS
Python, SQL, Pandas, NumPy, Machine Learning, Power BI, Excel, Data Analysis, Tableau

EDUCATION
MCA - GLA University 2022-2024

EXPERIENCE
Data Analyst, TechCorp (2022-2024)
Developed dashboards using Power BI and Python.

PROJECTS
Customer Churn Prediction using Scikit-learn and Python.
Sales Dashboard in Power BI with KPI reporting.

CERTIFICATIONS
Python for Data Science - Coursera 2023
"""

SAMPLE_JD = """
We are looking for a Data Analyst with strong Python, SQL, Pandas, Power BI, Tableau,
Excel, and data analysis skills. Knowledge of ETL, data cleaning, KPI reporting,
and statistics required. Education: MCA or B.Tech. Experience: 2+ years.
"""


class FakeJob:
    title          = "Data Analyst"
    description    = SAMPLE_JD
    education_req  = "MCA"
    experience_req = "2+ years"


# ─── 1. Text Preprocessing ───────────────────────────────────────────────────

class TestPreprocessText:
    def test_lowercase(self):
        assert preprocess_text("Python SQL") == "python sql"

    def test_removes_special_chars(self):
        result = preprocess_text("hello! world@test.com")
        assert "@" not in result
        assert "!" not in result

    def test_normalises_whitespace(self):
        result = preprocess_text("  hello   world  ")
        assert result == "hello world"   # multiple spaces collapsed to single

    def test_empty_string(self):
        assert preprocess_text("") == ""

    def test_digits_preserved(self):
        assert "2024" in preprocess_text("Year: 2024")


# ─── 2. Skill Extraction ─────────────────────────────────────────────────────

class TestExtractSkills:
    def test_detects_known_skills(self):
        skills = extract_skills("I know Python, SQL, and Pandas")
        assert "Python" in skills
        assert "Sql" in skills or "SQL" in skills.upper()

    def test_returns_list(self):
        assert isinstance(extract_skills(SAMPLE_RESUME), list)

    def test_no_duplicates(self):
        skills = extract_skills("Python Python python PYTHON")
        assert len([s for s in skills if s.lower() == "python"]) == 1

    def test_empty_text_returns_empty(self):
        assert extract_skills("") == []

    def test_multi_word_skill(self):
        skills = extract_skills("I have machine learning experience")
        assert "Machine Learning" in skills

    def test_case_insensitive_match(self):
        skills = extract_skills("PYTHON SQL PANDAS")
        assert "Python" in skills

    def test_full_resume_skills(self):
        skills = extract_skills(SAMPLE_RESUME)
        assert len(skills) > 0
        assert "Python" in skills


# ─── 3. Skill Gap Analysis ───────────────────────────────────────────────────

class TestSkillGap:
    def test_missing_skills(self):
        resume = ["Python", "SQL"]
        jd     = ["Python", "SQL", "Tableau", "Power Bi"]
        missing = get_missing_skills(resume, jd)
        assert "Tableau" in missing
        assert "Power Bi" in missing
        assert "Python" not in missing

    def test_matching_skills(self):
        resume = ["Python", "SQL", "Excel"]
        jd     = ["Python", "SQL", "Tableau"]
        matching = get_matching_skills(resume, jd)
        assert "Python" in matching
        assert "sql" in [m.lower() for m in matching]
        matching_lower = [m.lower() for m in matching]
        assert "tableau" not in matching_lower

    def test_coverage_full(self):
        skills = ["Python", "SQL"]
        assert skill_coverage_percent(skills, skills) == 100.0

    def test_coverage_zero(self):
        assert skill_coverage_percent(["Java"], ["Python", "SQL"]) == 0.0

    def test_coverage_partial(self):
        pct = skill_coverage_percent(["Python"], ["Python", "SQL"])
        assert pct == 50.0

    def test_coverage_empty_jd(self):
        assert skill_coverage_percent(["Python"], []) == 0.0

    def test_no_missing_when_all_present(self):
        assert get_missing_skills(["Python", "SQL"], ["Python", "SQL"]) == []


# ─── 4. TF-IDF Similarity ────────────────────────────────────────────────────

class TestTFIDF:
    def test_identical_texts_high_score(self):
        text = "Python data analysis pandas sql machine learning"
        score = compute_text_similarity(text, text)
        assert score >= 90.0

    def test_unrelated_texts_low_score(self):
        t1 = "Python data analysis machine learning"
        t2 = "cooking recipes vegetables kitchen chef food"
        score = compute_text_similarity(t1, t2)
        assert score < 15.0

    def test_returns_float(self):
        score = compute_text_similarity("python", "sql")
        assert isinstance(score, float)

    def test_score_in_range(self):
        score = compute_text_similarity(SAMPLE_RESUME, SAMPLE_JD)
        assert 0.0 <= score <= 100.0

    def test_empty_text_returns_zero(self):
        score = compute_text_similarity("", "python sql")
        assert score == 0.0


# ─── 5. Keyword Extraction ───────────────────────────────────────────────────

class TestKeywords:
    def test_returns_list(self):
        kw = extract_top_keywords(SAMPLE_JD)
        assert isinstance(kw, list)

    def test_returns_n_keywords(self):
        kw = extract_top_keywords(SAMPLE_JD, n=5)
        assert len(kw) <= 5

    def test_empty_text(self):
        kw = extract_top_keywords("")
        assert kw == []

    def test_keyword_score_full(self):
        text = "python sql pandas machine learning"
        kw = ["python", "sql"]
        score = compute_keyword_score(text, kw)
        assert score == 100.0

    def test_keyword_score_empty(self):
        assert compute_keyword_score("python", []) == 0.0

    def test_keyword_score_partial(self):
        score = compute_keyword_score("python sql", ["python", "java"])
        assert score == 50.0


# ─── 6. Content Score ────────────────────────────────────────────────────────

class TestContentScore:
    def test_full_resume_high_score(self):
        score = compute_content_score(SAMPLE_RESUME)
        assert score >= 60.0

    def test_empty_text_low_score(self):
        score = compute_content_score("")
        assert score == 0.0

    def test_returns_float_in_range(self):
        score = compute_content_score("experience education skills project")
        assert 0.0 <= score <= 100.0

    def test_single_section(self):
        score = compute_content_score("skills: python sql")
        assert score > 0.0


# ─── 7. Experience & Education Matching ──────────────────────────────────────

class TestExperienceEducation:
    def test_experience_match_sufficient(self):
        score = compute_experience_score(
            "Worked at company (2020-2024) data analyst", "2+ years"
        )
        assert score >= 80.0

    def test_experience_not_specified(self):
        score = compute_experience_score("Python developer", "Not specified")
        assert score == 50.0

    def test_experience_no_years_in_resume(self):
        score = compute_experience_score("Python developer SQL", "3 years")
        assert score == 30.0

    def test_education_mca_required_mca_present(self):
        score = compute_education_score("MCA from GLA University 2024", "MCA")
        assert score == 100.0

    def test_education_not_specified(self):
        score = compute_education_score("B.Tech graduate", "Not specified")
        assert score == 50.0

    def test_education_below_requirement(self):
        score = compute_education_score("10th pass", "Master degree required")
        assert score < 100.0


# ─── 8. Role Detection ───────────────────────────────────────────────────────

class TestRoleDetection:
    def test_detects_data_analyst(self):
        text = "Data Analyst with SQL, Power BI, Excel, Tableau, Python, Pandas, KPI, ETL, reporting"
        role, conf = detect_role(text)
        assert role == "Data Analyst"
        assert conf >= 3

    def test_returns_not_detected_on_empty(self):
        role, conf = detect_role("")
        assert role == "Not detected"
        assert conf == 0

    def test_minimum_confidence_threshold(self):
        # Only 1 keyword — should not declare a role
        _, conf = detect_role("python")
        assert conf < 3  # role may vary but conf below threshold

    def test_returns_tuple(self):
        result = detect_role(SAMPLE_RESUME)
        assert isinstance(result, tuple)
        assert len(result) == 2

    def test_ml_engineer_detection(self):
        text = ("Machine learning engineer with TensorFlow, PyTorch, deep learning, "
                "NLP, neural network, model training, feature engineering, Scikit-learn")
        role, conf = detect_role(text)
        assert role == "Machine Learning Engineer"


# ─── 9. Final Score Calculation ──────────────────────────────────────────────

class TestFinalScore:
    def test_all_100_gives_100(self):
        assert compute_final_score(100, 100, 100, 100, 100) == 100.0

    def test_all_0_gives_0(self):
        assert compute_final_score(0, 0, 0, 0, 0) == 0.0

    def test_returns_float(self):
        assert isinstance(compute_final_score(50, 60, 70, 80, 40), float)

    def test_capped_at_100(self):
        assert compute_final_score(100, 100, 100, 100, 100) <= 100.0

    def test_weights_sum(self):
        # 30+35+20+10+5 = 100% so full inputs should give full score
        score = compute_final_score(100, 100, 100, 100, 100)
        assert abs(score - 100.0) < 0.1


# ─── 10. Full Analysis Integration ───────────────────────────────────────────

class TestRunFullAnalysis:
    def test_returns_dict(self):
        result = run_full_analysis(SAMPLE_RESUME, FakeJob())
        assert isinstance(result, dict)

    def test_required_keys_present(self):
        result = run_full_analysis(SAMPLE_RESUME, FakeJob())
        required = ["final_score","text_similarity","skill_score","keyword_score",
                    "content_score","experience_score","education_score",
                    "resume_role","job_role","matching_skills","missing_skills",
                    "missing_keywords","suggestions","resources","skill_coverage"]
        for key in required:
            assert key in result, f"Missing key: {key}"

    def test_scores_in_range(self):
        result = run_full_analysis(SAMPLE_RESUME, FakeJob())
        for key in ["final_score","skill_score","keyword_score","content_score"]:
            assert 0.0 <= result[key] <= 100.0, f"{key} out of range"

    def test_matching_skills_are_list(self):
        result = run_full_analysis(SAMPLE_RESUME, FakeJob())
        assert isinstance(result["matching_skills"], list)

    def test_suggestions_not_empty(self):
        result = run_full_analysis(SAMPLE_RESUME, FakeJob())
        assert len(result["suggestions"]) > 0


# ─── 11. Suggestions ─────────────────────────────────────────────────────────

class TestSuggestions:
    def test_returns_list(self):
        sugs = generate_suggestions(["Tableau"], ["etl"], "Data Analyst", "Data Analyst")
        assert isinstance(sugs, list)

    def test_missing_skills_mentioned(self):
        sugs = generate_suggestions(["Tableau", "Docker"], [], "Data Analyst", "Data Analyst")
        combined = " ".join(sugs).lower()
        assert "tableau" in combined or "docker" in combined

    def test_role_mismatch_generates_suggestion(self):
        sugs = generate_suggestions([], [], "Machine Learning Engineer", "Data Analyst")
        combined = " ".join(sugs).lower()
        assert "machine learning" in combined or "data analyst" in combined

    def test_no_missing_still_returns_generic(self):
        sugs = generate_suggestions([], [], "Data Analyst", "Data Analyst")
        assert len(sugs) >= 1


# ─── 12. Learning Resources ──────────────────────────────────────────────────

class TestLearningResources:
    def test_returns_list_of_dicts(self):
        links = get_resource_links(["Python", "SQL"])
        assert isinstance(links, list)
        for item in links:
            assert "skill" in item
            assert "url"   in item

    def test_max_6_resources(self):
        skills = ["Python","SQL","Excel","Power Bi","Tableau","Docker","React","Java"]
        links = get_resource_links(skills)
        assert len(links) <= 6

    def test_url_starts_with_https(self):
        links = get_resource_links(["Python"])
        assert links[0]["url"].startswith("https://")

    def test_empty_missing_returns_empty(self):
        assert get_resource_links([]) == []


# ─── 13. Candidate Info Extraction ───────────────────────────────────────────

class TestCandidateInfo:
    def test_detects_email(self):
        info = extract_candidate_info("Name: John\nEmail: john@example.com\nPhone: 9876543210")
        assert info["email"] == "john@example.com"

    def test_detects_phone(self):
        info = extract_candidate_info("John Doe\njohndoe@email.com\n+91-9876543210")
        assert info["phone"] != "Not detected"

    def test_no_email_returns_not_detected(self):
        info = extract_candidate_info("Just some random text with no contact info")
        assert info["email"] == "Not detected"

    def test_returns_dict_with_three_keys(self):
        info = extract_candidate_info(SAMPLE_RESUME)
        assert "name" in info
        assert "email" in info
        assert "phone" in info

    def test_full_resume(self):
        info = extract_candidate_info(SAMPLE_RESUME)
        assert info["email"] == "johndoe@email.com"


# ─── Main ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import subprocess, sys
    result = subprocess.run(
        [sys.executable, "-m", "pytest", __file__, "-v", "--tb=short"],
        capture_output=False
    )
    sys.exit(result.returncode)
