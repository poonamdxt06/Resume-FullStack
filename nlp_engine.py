"""
nlp_engine.py
NLP / ML core for AI-Powered Resume Screening & Job Matching System
GLA University — MCA Semester IV Major Project

All functions are preserved from the original mini-project and extended.
Scoring weights used here are project-defined and academically documented.
"""

import re
import json
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# ─────────────────────────────────────────────────────────────────────────────
# SKILL DICTIONARY  (7 categories, 100+ skills)
# ─────────────────────────────────────────────────────────────────────────────

SKILLS_DB = {
    "programming": [
        "python", "java", "javascript", "typescript", "c++", "c#", "c",
        "ruby", "go", "rust", "php", "swift", "kotlin", "scala", "r",
        "matlab", "bash", "shell", "perl", "vba"
    ],
    "web": [
        "html", "css", "react", "angular", "vue", "nodejs", "express",
        "django", "flask", "fastapi", "spring", "bootstrap", "tailwind",
        "jquery", "graphql", "rest", "api", "next.js", "nuxt", "webpack",
        "sass", "redux"
    ],
    "data": [
        "sql", "mysql", "postgresql", "mongodb", "sqlite", "oracle", "redis",
        "cassandra", "elasticsearch", "pandas", "numpy", "scipy",
        "matplotlib", "seaborn", "plotly", "dax", "etl", "data warehouse",
        "data cleaning", "data analysis", "statistics"
    ],
    "ml_ai": [
        "machine learning", "deep learning", "nlp", "computer vision",
        "tensorflow", "pytorch", "keras", "scikit-learn", "xgboost",
        "lightgbm", "transformers", "bert", "gpt", "neural network",
        "random forest", "regression", "classification", "clustering",
        "feature engineering", "model deployment", "mlops"
    ],
    "cloud_devops": [
        "aws", "azure", "gcp", "docker", "kubernetes", "terraform",
        "jenkins", "ci/cd", "git", "github", "gitlab", "linux", "devops",
        "microservices", "ansible", "monitoring", "nginx"
    ],
    "bi_analytics": [
        "excel", "power bi", "tableau", "looker", "qlik", "spark",
        "hadoop", "airflow", "dbt", "kpi", "dashboard", "reporting",
        "pivot", "vlookup", "visualization"
    ],
    "soft_skills": [
        "communication", "teamwork", "leadership", "problem solving",
        "agile", "scrum", "project management", "jira", "confluence",
        "time management", "critical thinking", "presentation"
    ]
}

ALL_SKILLS = [skill for group in SKILLS_DB.values() for skill in group]

# ─────────────────────────────────────────────────────────────────────────────
# ROLE KEYWORDS
# ─────────────────────────────────────────────────────────────────────────────

ROLE_KEYWORDS = {
    "Data Analyst": [
        "sql", "excel", "power bi", "tableau", "data analysis", "python",
        "pandas", "statistics", "visualization", "dashboard", "etl",
        "reporting", "kpi", "data cleaning", "pivot", "looker", "dax"
    ],
    "Data Scientist": [
        "statistics", "machine learning", "python", "r", "data analysis",
        "visualization", "hypothesis testing", "a/b testing", "modeling",
        "pandas", "numpy", "scipy", "research", "insights", "feature engineering"
    ],
    "Machine Learning Engineer": [
        "machine learning", "deep learning", "tensorflow", "pytorch",
        "scikit-learn", "nlp", "neural network", "model", "training",
        "prediction", "algorithm", "feature engineering", "bert",
        "transformers", "xgboost", "mlops", "model deployment"
    ],
    "Web Developer": [
        "html", "css", "javascript", "react", "angular", "vue", "nodejs",
        "frontend", "backend", "responsive", "bootstrap", "tailwind",
        "jquery", "webpack", "typescript", "rest api", "next.js"
    ],
    "Backend Developer": [
        "nodejs", "python", "java", "api", "rest", "graphql",
        "microservices", "docker", "kubernetes", "postgresql", "mongodb",
        "redis", "spring", "django", "fastapi", "express", "ci/cd"
    ],
    "Software Developer": [
        "software", "development", "programming", "git", "agile", "scrum",
        "debugging", "testing", "code review", "object oriented",
        "design patterns", "algorithms", "data structures", "java",
        "python", "c++"
    ],
    "DevOps Engineer": [
        "docker", "kubernetes", "jenkins", "ci/cd", "aws", "azure", "gcp",
        "terraform", "ansible", "linux", "bash", "monitoring", "devops",
        "infrastructure", "automation", "nginx"
    ],
    "Business Analyst": [
        "requirements", "business analysis", "stakeholder", "use case",
        "process", "documentation", "uml", "jira", "agile", "workflow",
        "gap analysis", "reporting", "excel", "sql", "presentation"
    ]
}

# ─────────────────────────────────────────────────────────────────────────────
# LEARNING RESOURCES
# ─────────────────────────────────────────────────────────────────────────────

YOUTUBE_RESOURCES = {
    "python":          "https://www.youtube.com/watch?v=_uQrJ0TkZlc",
    "sql":             "https://www.youtube.com/watch?v=HXV3zeQKqGY",
    "machine learning":"https://www.youtube.com/watch?v=GwIo3gDZCVQ",
    "deep learning":   "https://www.youtube.com/watch?v=aircAruvnKk",
    "tensorflow":      "https://www.youtube.com/watch?v=tPYj3fFJGjk",
    "pytorch":         "https://www.youtube.com/watch?v=Z_ikDlimN6A",
    "react":           "https://www.youtube.com/watch?v=SqcY0GlETPk",
    "nodejs":          "https://www.youtube.com/watch?v=Oe421EPjeBE",
    "docker":          "https://www.youtube.com/watch?v=fqMOX6JJhGo",
    "kubernetes":      "https://www.youtube.com/watch?v=X48VuDVv0do",
    "aws":             "https://www.youtube.com/watch?v=ulprqHHWlng",
    "excel":           "https://www.youtube.com/watch?v=Vl0H-qTclOg",
    "power bi":        "https://www.youtube.com/watch?v=TmhQCQr_DXXI",
    "tableau":         "https://www.youtube.com/watch?v=TPMlZxRRaBQ",
    "javascript":      "https://www.youtube.com/watch?v=PkZNo7MFNFg",
    "java":            "https://www.youtube.com/watch?v=eIrMbAQSU34",
    "git":             "https://www.youtube.com/watch?v=RGOj5yH7evk",
    "nlp":             "https://www.youtube.com/watch?v=X2vAabgKiuM",
    "pandas":          "https://www.youtube.com/watch?v=vmEHCJofslg",
    "scikit-learn":    "https://www.youtube.com/watch?v=0B5eIE_1vpU",
    "django":          "https://www.youtube.com/watch?v=rHux0gMZ3Eg",
    "flask":           "https://www.youtube.com/watch?v=Z1RJmh_OqeA",
    "mongodb":         "https://www.youtube.com/watch?v=ofme2o29ngU",
    "postgresql":      "https://www.youtube.com/watch?v=qw--VYLpxG4",
    "c++":             "https://www.youtube.com/watch?v=vLnPwxZdW4Y",
    "linux":           "https://www.youtube.com/watch?v=ROjZy1WbCIA",
    "agile":           "https://www.youtube.com/watch?v=Z9QbYZh1YXY",
    "default":         "https://www.youtube.com/results?search_query="
}

# ─────────────────────────────────────────────────────────────────────────────
# SCORING WEIGHTS (project-defined — documented for academic clarity)
# These weights are configured for this project and are not scientifically
# validated against a benchmark dataset. They represent a reasonable
# multi-factor approach for an academic demonstration system.
# ─────────────────────────────────────────────────────────────────────────────

SCORE_WEIGHTS = {
    "text_similarity":  0.30,   # TF-IDF cosine similarity of full texts
    "skill_score":      0.35,   # % of required JD skills found in resume
    "keyword_score":    0.20,   # % of top JD keywords found in resume
    "content_score":    0.10,   # presence of standard resume sections
    "experience_score": 0.05,   # heuristic experience-years comparison
}
# Note: education_score is calculated separately and displayed but
# not included in the weighted final score due to unreliable extraction.


# ─────────────────────────────────────────────────────────────────────────────
# TEXT PREPROCESSING
# ─────────────────────────────────────────────────────────────────────────────

def preprocess_text(text):
    """Lowercase, remove special chars, normalize whitespace."""
    text = text.lower()
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


# ─────────────────────────────────────────────────────────────────────────────
# PDF TEXT EXTRACTION  (preserved from mini-project)
# ─────────────────────────────────────────────────────────────────────────────

def extract_text_from_pdf(pdf_file):
    """Extract text from an uploaded PDF using pdfplumber."""
    import pdfplumber
    text = ""
    try:
        with pdfplumber.open(pdf_file) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
    except Exception:
        text = ""
    return text.strip()


# ─────────────────────────────────────────────────────────────────────────────
# CANDIDATE INFORMATION EXTRACTION
# ─────────────────────────────────────────────────────────────────────────────

def extract_candidate_info(text):
    """
    Extract basic contact information from resume text.
    Returns 'Not detected' for any field that cannot be confidently found.
    """
    info = {
        "name":  "Not detected",
        "email": "Not detected",
        "phone": "Not detected",
    }

    # Email — reliable regex
    email_match = re.search(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", text)
    if email_match:
        info["email"] = email_match.group()

    # Phone — common Indian/international formats
    phone_match = re.search(
        r"(\+?\d{1,3}[\s\-]?)?(\(?\d{3}\)?[\s\-]?)?\d{3}[\s\-]?\d{4}", text
    )
    if phone_match:
        raw = phone_match.group().strip()
        if len(re.sub(r"\D", "", raw)) >= 7:
            info["phone"] = raw

    # Name — first non-empty line that looks like a name (≤5 words, no digits)
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    for line in lines[:6]:
        words = line.split()
        if 1 < len(words) <= 5 and all(w[0].isupper() for w in words if w.isalpha()):
            if not re.search(r"\d|@|\.|http", line):
                info["name"] = line
                break

    return info


def extract_sections(text):
    """
    Heuristically detect education, experience, projects, certifications
    from resume text. Returns lists of detected text blocks.
    If a section cannot be found, returns an empty list.
    """
    text_lower = text.lower()

    section_markers = {
        "education":      r"(education|academic|qualification|degree)",
        "experience":     r"(experience|employment|work history|career)",
        "projects":       r"(project|portfolio)",
        "certifications": r"(certif|accreditation|license|course)",
    }

    result = {k: [] for k in section_markers}

    lines = text.split("\n")
    current_section = None
    buffer = []

    for line in lines:
        line_l = line.lower().strip()
        matched = False
        for sec, pattern in section_markers.items():
            if re.search(pattern, line_l) and len(line_l) < 60:
                if current_section and buffer:
                    result[current_section].append(" ".join(buffer).strip())
                current_section = sec
                buffer = []
                matched = True
                break
        if not matched and current_section and line.strip():
            buffer.append(line.strip())

    if current_section and buffer:
        result[current_section].append(" ".join(buffer).strip())

    # Trim each section to reasonable size
    for k in result:
        result[k] = [s[:300] for s in result[k] if s][:5]

    return result


# ─────────────────────────────────────────────────────────────────────────────
# SKILL EXTRACTION  (preserved from mini-project)
# ─────────────────────────────────────────────────────────────────────────────

def extract_skills(text):
    """Extract skills present in text using word-boundary regex matching."""
    text_lower = text.lower()
    found = []
    for skill in ALL_SKILLS:
        pattern = r"\b" + re.escape(skill) + r"\b"
        if re.search(pattern, text_lower):
            found.append(skill.title())
    return sorted(list(set(found)))


def get_missing_skills(resume_skills, jd_skills):
    """Return skills required by JD but absent from resume."""
    r = set(s.lower() for s in resume_skills)
    j = set(s.lower() for s in jd_skills)
    return sorted([s.title() for s in (j - r)])


def get_matching_skills(resume_skills, jd_skills):
    """Return skills present in both resume and JD."""
    r = set(s.lower() for s in resume_skills)
    j = set(s.lower() for s in jd_skills)
    return sorted([s.title() for s in (r & j)])


def skill_coverage_percent(resume_skills, jd_skills):
    """Percentage of JD skills covered by resume."""
    if not jd_skills:
        return 0.0
    matched = len(get_matching_skills(resume_skills, jd_skills))
    return round((matched / len(jd_skills)) * 100, 1)


# ─────────────────────────────────────────────────────────────────────────────
# TF-IDF SCORING  (preserved from mini-project)
# ─────────────────────────────────────────────────────────────────────────────

def compute_text_similarity(resume_text, jd_text):
    """TF-IDF vectorisation + cosine similarity → 0–100 percentage."""
    try:
        vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        matrix = vec.fit_transform([preprocess_text(resume_text),
                                    preprocess_text(jd_text)])
        score = cosine_similarity(matrix[0:1], matrix[1:2])[0][0]
        return round(float(score) * 100, 1)
    except Exception:
        return 0.0


def extract_top_keywords(text, n=15):
    """Extract top N TF-IDF keywords from a document."""
    try:
        vec = TfidfVectorizer(stop_words="english", max_features=100,
                              ngram_range=(1, 2))
        vec.fit_transform([preprocess_text(text)])
        scores = dict(zip(vec.get_feature_names_out(), vec.idf_))
        sorted_kw = sorted(scores.items(), key=lambda x: x[1])[:n]
        return [kw for kw, _ in sorted_kw]
    except Exception:
        return []


def compute_keyword_score(resume_text, jd_keywords):
    """% of top JD keywords found in resume text."""
    if not jd_keywords:
        return 0.0
    resume_lower = resume_text.lower()
    matched = sum(1 for kw in jd_keywords if kw.lower() in resume_lower)
    return round((matched / len(jd_keywords)) * 100, 1)


def compute_content_score(resume_text):
    """
    Score based on presence of standard resume sections.
    Indicators: experience, education, skills, project,
                achievement, certification, summary, objective.
    """
    indicators = [
        "experience", "education", "skills", "project",
        "achievement", "certification", "summary", "objective"
    ]
    resume_lower = resume_text.lower()
    found = sum(1 for ind in indicators if ind in resume_lower)
    return round(min((found / len(indicators)) * 100, 100), 1)


def compute_skill_score(resume_skills, jd_skills):
    """% of required JD skills present in resume."""
    if not jd_skills:
        return 50.0
    matched = len(get_matching_skills(resume_skills, jd_skills))
    return round((matched / len(jd_skills)) * 100, 1)


def compute_experience_score(resume_text, job_experience_req):
    """
    Heuristic comparison of resume experience with job requirement.
    This is a best-effort estimate; not a reliable extraction.
    """
    if not job_experience_req or job_experience_req == "Not specified":
        return 50.0

    # Try to find a year count in the job requirement
    req_match = re.search(r"(\d+)", str(job_experience_req))
    if not req_match:
        return 50.0
    req_years = int(req_match.group(1))

    # Try to count years mentioned in resume
    year_mentions = re.findall(r"\b(20\d{2}|19\d{2})\b", resume_text)
    unique_years = sorted(set(int(y) for y in year_mentions))
    if len(unique_years) >= 2:
        implied_years = unique_years[-1] - unique_years[0]
    else:
        implied_years = 0

    if implied_years >= req_years:
        return 100.0
    elif implied_years == 0:
        return 30.0
    else:
        return round((implied_years / req_years) * 100, 1)


def compute_education_score(resume_text, job_education_req):
    """
    Heuristic education level comparison.
    Returns 0–100 or 50 (neutral) when uncertain.
    """
    if not job_education_req or job_education_req == "Not specified":
        return 50.0

    edu_levels = {
        "phd": 5, "doctorate": 5, "m.tech": 4, "m.e.": 4, "mtech": 4,
        "mca": 4, "mba": 4, "msc": 4, "m.sc": 4, "master": 4,
        "b.tech": 3, "btech": 3, "bca": 3, "bsc": 3, "b.sc": 3,
        "bachelor": 3, "graduate": 3, "diploma": 2, "12th": 1, "10th": 1
    }

    req_lower  = job_education_req.lower()
    text_lower = resume_text.lower()

    req_level  = max((v for k, v in edu_levels.items() if k in req_lower), default=3)
    cand_level = max((v for k, v in edu_levels.items() if k in text_lower), default=0)

    if cand_level == 0:
        return 50.0
    if cand_level >= req_level:
        return 100.0
    diff = req_level - cand_level
    return max(0.0, round(100 - diff * 25, 1))


# ─────────────────────────────────────────────────────────────────────────────
# ROLE DETECTION  (improved from mini-project — adds confidence threshold)
# ─────────────────────────────────────────────────────────────────────────────

def detect_role(text):
    """
    Detect most likely job role from text.
    Returns (role_name, confidence_count).
    Returns ('Not detected', 0) when no role has sufficient evidence.
    """
    text_lower = text.lower()
    role_scores = {}
    for role, keywords in ROLE_KEYWORDS.items():
        score = sum(
            1 for kw in keywords
            if re.search(r"\b" + re.escape(kw) + r"\b", text_lower)
        )
        role_scores[role] = score

    best_role  = max(role_scores, key=role_scores.get)
    best_score = role_scores[best_role]

    # Minimum 3 keyword matches required to declare a role
    if best_score < 3:
        return "Not detected", best_score
    return best_role, best_score


# ─────────────────────────────────────────────────────────────────────────────
# FINAL MULTI-FACTOR SCORE
# ─────────────────────────────────────────────────────────────────────────────

def compute_final_score(text_sim, skill_sc, keyword_sc, content_sc, experience_sc):
    """
    Weighted combination of five score components.
    Weights are project-defined (see SCORE_WEIGHTS above).
    """
    final = (
        SCORE_WEIGHTS["text_similarity"]  * text_sim     +
        SCORE_WEIGHTS["skill_score"]      * skill_sc     +
        SCORE_WEIGHTS["keyword_score"]    * keyword_sc   +
        SCORE_WEIGHTS["content_score"]    * content_sc   +
        SCORE_WEIGHTS["experience_score"] * experience_sc
    )
    return round(min(final, 100.0), 1)


# ─────────────────────────────────────────────────────────────────────────────
# FULL ANALYSIS  (single entry point used by routes)
# ─────────────────────────────────────────────────────────────────────────────

def run_full_analysis(resume_text, job):
    """
    Run complete resume-job matching analysis.
    `job` is a Job model instance (or a dict with the same keys for testing).
    Returns a dict of all computed values ready to store in Analysis model.
    """
    jd_text = job.description if hasattr(job, "description") else job["description"]
    education_req  = getattr(job, "education_req",  None) or job.get("education_req",  "")
    experience_req = getattr(job, "experience_req", None) or job.get("experience_req", "")

    # Step 1 — Skill extraction
    resume_skills = extract_skills(resume_text)
    jd_skills     = extract_skills(jd_text)
    matching      = get_matching_skills(resume_skills, jd_skills)
    missing       = get_missing_skills(resume_skills, jd_skills)

    # Step 2 — Keyword analysis
    jd_keywords      = extract_top_keywords(jd_text, 15)
    missing_keywords = [kw for kw in jd_keywords if kw.lower() not in resume_text.lower()]

    # Step 3 — Role detection
    resume_role, resume_conf = detect_role(resume_text)
    jd_role,     jd_conf    = detect_role(jd_text)

    # Step 4 — Individual scores
    text_sim    = compute_text_similarity(resume_text, jd_text)
    skill_sc    = compute_skill_score(resume_skills, jd_skills)
    keyword_sc  = compute_keyword_score(resume_text, jd_keywords)
    content_sc  = compute_content_score(resume_text)
    exp_sc      = compute_experience_score(resume_text, experience_req)
    edu_sc      = compute_education_score(resume_text, education_req)

    # Step 5 — Final weighted score
    final = compute_final_score(text_sim, skill_sc, keyword_sc, content_sc, exp_sc)

    # Step 6 — Suggestions
    job_title = getattr(job, "title", None) or (job.get("title", "") if isinstance(job, dict) else "")
    suggestions = generate_suggestions(missing, missing_keywords, jd_role, resume_role, job_title)

    # Step 7 — Learning resources
    resources = get_resource_links(missing)

    return {
        "text_similarity":  text_sim,
        "skill_score":      skill_sc,
        "keyword_score":    keyword_sc,
        "content_score":    content_sc,
        "experience_score": exp_sc,
        "education_score":  edu_sc,
        "final_score":      final,
        "resume_role":      resume_role,
        "job_role":         jd_role,
        "role_confidence":  resume_conf,
        "resume_skills":    resume_skills,
        "jd_skills":        jd_skills,
        "matching_skills":  matching,
        "missing_skills":   missing,
        "jd_keywords":      jd_keywords,
        "missing_keywords": missing_keywords[:8],
        "suggestions":      suggestions,
        "resources":        resources,
        "skill_coverage":   skill_coverage_percent(resume_skills, jd_skills),
    }


# ─────────────────────────────────────────────────────────────────────────────
# SUGGESTION GENERATOR  (structured and role-aware)
# ─────────────────────────────────────────────────────────────────────────────

def generate_suggestions(missing_skills, missing_keywords, jd_role,
                         resume_role, job_title=""):
    """Generate actionable, structured improvement suggestions."""
    suggestions = []

    if missing_skills:
        top = missing_skills[:3]
        suggestions.append(
            f"Add hands-on projects showcasing {', '.join(top)} to strengthen your profile."
        )

    if missing_keywords:
        top_kw = missing_keywords[:4]
        suggestions.append(
            f"Incorporate these keywords naturally in your experience section: "
            f"{', '.join(top_kw)}."
        )

    if jd_role != resume_role and jd_role != "Not detected":
        suggestions.append(
            f"Your resume reflects a '{resume_role}' profile, but the target job "
            f"requires '{jd_role}' skills. Tailor your summary to bridge this gap."
        )

    suggestions.append(
        "Add quantifiable achievements (e.g., 'Reduced processing time by 30%') "
        "to increase ATS scoring and recruiter attention."
    )
    suggestions.append(
        "Include a GitHub or portfolio link with projects relevant to the target role."
    )

    if job_title:
        suggestions.append(
            f"Mirror the exact job title '{job_title}' in your resume headline or "
            f"professional summary section."
        )

    # Role-specific tips
    if jd_role == "Data Analyst":
        suggestions.append(
            "Highlight dashboards or reports you built — mention the tool "
            "(Power BI/Tableau) and the business impact achieved."
        )
    elif jd_role in ("Machine Learning Engineer", "Data Scientist"):
        suggestions.append(
            "List model performance metrics and dataset sizes in project descriptions "
            "(e.g., 'Achieved 92% accuracy on 50K sample dataset')."
        )
    elif jd_role in ("Web Developer", "Backend Developer"):
        suggestions.append(
            "Link live demos or GitHub repos for each major project. Mention "
            "tech stack, scale, and your specific contribution."
        )
    elif jd_role == "DevOps Engineer":
        suggestions.append(
            "Describe infrastructure scale (servers, containers, pipelines) and "
            "tools used in each DevOps project."
        )

    return suggestions


# ─────────────────────────────────────────────────────────────────────────────
# LEARNING RESOURCES  (preserved from mini-project)
# ─────────────────────────────────────────────────────────────────────────────

def get_resource_links(missing_skills):
    """Return YouTube learning resource links for up to 6 missing skills."""
    links = []
    for skill in missing_skills[:6]:
        skill_lower = skill.lower()
        url = YOUTUBE_RESOURCES.get(
            skill_lower,
            YOUTUBE_RESOURCES["default"] + skill_lower.replace(" ", "+")
        )
        links.append({"skill": skill, "url": url})
    return links


# ─────────────────────────────────────────────────────────────────────────────
# JOB RECOMMENDATION ENGINE
# ─────────────────────────────────────────────────────────────────────────────

def recommend_jobs(resume_text, jobs, top_n=10):
    """
    Compare a resume against a list of Job objects and return
    ranked recommendations with per-job analysis.
    """
    recommendations = []
    resume_skills = extract_skills(resume_text)

    for job in jobs:
        result = run_full_analysis(resume_text, job)
        recommendations.append({
            "job":           job,
            "final_score":   result["final_score"],
            "matching_skills": result["matching_skills"],
            "missing_skills":  result["missing_skills"],
            "skill_coverage":  result["skill_coverage"],
            "job_role":        result["job_role"],
        })

    # Sort by final score descending
    recommendations.sort(key=lambda x: x["final_score"], reverse=True)
    return recommendations[:top_n]
