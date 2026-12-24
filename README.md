# AI-Powered Resume Screening & Job Matching System

**MCA Semester IV Major Project**  
GLA University — Centre for Distance and Online Education (CDOE)

---

## Project Description

An intelligent web-based platform that screens resumes against job descriptions using
**TF-IDF vectorisation**, **Cosine Similarity**, and a **multi-factor NLP scoring engine**.
The system provides ATS compatibility scores, skill gap analysis, role detection,
candidate ranking for recruiters, and personalised improvement suggestions.

> **Academic Integrity Note:** Score weights are project-defined for demonstration purposes
> and are not scientifically validated against a benchmark dataset.
> This system is a decision-support tool and must not be used as the sole basis for hiring decisions.

---

## Features

### Candidate
- Register/Login with role-based access
- Upload PDF resume (text-based PDFs only)
- Automatic extraction of skills, contact info, education, experience, projects
- Browse available job postings
- Analyze resume vs any job — get ATS score, skill gap, keyword gap, role analysis
- Persistent analysis history
- AI-assisted improvement suggestions
- YouTube learning resource links for missing skills
- Job recommendation engine (ranks all jobs by match score)
- Downloadable PDF analysis reports

### Recruiter/Admin
- Post, edit, delete, activate/deactivate job openings
- View all candidates on the platform
- View candidate profiles and resumes
- Rank candidates for any job by AI match score
- Platform-wide analytics dashboard
- View all past analyses

---

## Technology Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.10+, Flask 3.0 |
| Database | SQLite, SQLAlchemy, Flask-SQLAlchemy |
| Authentication | Flask-Login, Werkzeug password hashing |
| NLP / ML | Scikit-learn (TF-IDF, Cosine Similarity) |
| PDF Extraction | pdfplumber |
| PDF Reports | ReportLab |
| Frontend | HTML5, Tailwind CSS (CDN), JavaScript |
| Charts | Chart.js (CDN) |
| Fonts | Google Fonts (Syne, DM Sans) |
| Tests | pytest |

---

## Project Structure

```
/project
├── app.py                   # Flask app — all routes
├── models.py                # SQLAlchemy models (User, Resume, Job, Analysis)
├── nlp_engine.py            # All NLP/ML functions (TF-IDF, matching, extraction)
├── pdf_generator.py         # ReportLab PDF report generation
├── requirements.txt
├── README.md
├── database.db              # Auto-created SQLite database
├── uploads/                 # Uploaded PDF files
├── tests/
│   └── test_nlp_engine.py   # 68 white-box unit tests
└── templates/
    ├── base.html             # Shared layout (nav, blobs, dark mode, flash messages)
    ├── landing.html          # Public landing page
    ├── auth/
    │   ├── login.html
    │   └── register.html
    ├── candidate/
    │   ├── dashboard.html
    │   ├── upload.html
    │   ├── resume_detail.html
    │   ├── jobs.html
    │   ├── job_detail.html
    │   ├── analysis.html     # Main result page (charts, score ring, skills)
    │   ├── history.html
    │   ├── recommendations.html
    │   └── profile.html
    ├── recruiter/
    │   ├── dashboard.html
    │   ├── jobs.html
    │   ├── job_form.html     # Create / edit job
    │   ├── ranking.html      # Candidate ranking for a job
    │   ├── candidates.html
    │   └── candidate_detail.html
    └── errors/
        ├── 404.html
        ├── 403.html
        └── 500.html
```

---

## Installation & Setup

### 1. Clone / Download

```bash
cd your-project-folder
```

### 2. Create Virtual Environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the Application

```bash
python app.py
```

The app will:
- Create `database.db` automatically
- Seed demo accounts and 5 sample jobs
- Print: `✅ Demo data seeded`

Open your browser at: **http://127.0.0.1:5000**

---

## Demo Login Credentials

| Role | Email | Password |
|------|-------|----------|
| Candidate | candidate@demo.com | password123 |
| Recruiter | recruiter@demo.com | password123 |

> These are **demo accounts** seeded automatically for testing. Sample data is clearly labelled as demo data.

---

## How to Use

### As a Candidate
1. Register or login as **Candidate**
2. Go to **Upload** → Upload your PDF resume
3. Go to **Jobs** → Browse available positions
4. Click any job → Click **Analyze Resume** → Select your resume → Submit
5. View your ATS score, skill gap, role analysis, and suggestions
6. Download PDF report
7. Check **Matches** for automatic job recommendations

### As a Recruiter
1. Login as **Recruiter**
2. Go to **Jobs** → Post a new job with full description and required skills
3. View **Candidates** → Browse all registered candidates
4. Open any job → Click **Rank** → See all applicants ranked by AI score
5. Click **View Details** on any result for full analysis breakdown

---

## Running Tests

```bash
python -m pytest tests/ -v
```

Expected output: **68 passed**

Test categories:
- Text preprocessing (5 tests)
- Skill extraction (7 tests)
- Skill gap analysis (7 tests)
- TF-IDF similarity (5 tests)
- Keyword analysis (6 tests)
- Content scoring (4 tests)
- Experience & education matching (6 tests)
- Role detection (5 tests)
- Final score calculation (5 tests)
- Full analysis integration (5 tests)
- Suggestion generation (4 tests)
- Learning resources (4 tests)
- Candidate info extraction (5 tests)

---

## Scoring System

The multi-factor ATS score is a weighted combination:

| Component | Weight | Method |
|-----------|--------|--------|
| Text Similarity | 30% | TF-IDF + Cosine Similarity |
| Skill Match Score | 35% | % of JD skills found in resume |
| Keyword Coverage | 20% | % of JD keywords found in resume |
| Resume Content Score | 10% | Presence of standard sections |
| Experience Match | 5% | Heuristic year comparison |

> Education match is calculated and displayed but not included in the weighted score due to unreliable text extraction.

---

## Database Models

- **User** — id, name, email, password_hash, role, created_at
- **Resume** — id, user_id, filename, extracted_text, skills, education, experience, projects, certifications, candidate info
- **Job** — id, created_by, title, company, description, required_skills, preferred_skills, education_req, experience_req, location, employment_type
- **Analysis** — id, resume_id, job_id, user_id, all score components, roles, matching/missing skills, suggestions, resources

---

## All Application Routes

| Method | Route | Description |
|--------|-------|-------------|
| GET | / | Landing page |
| GET/POST | /register | Registration |
| GET/POST | /login | Login |
| GET | /logout | Logout |
| GET | /candidate/dashboard | Candidate dashboard |
| GET/POST | /candidate/upload | Upload resume |
| GET | /candidate/resume/<id> | View resume detail |
| POST | /candidate/resume/<id>/delete | Delete resume |
| GET | /jobs | Browse jobs (candidate) |
| GET | /jobs/<id> | Job detail |
| POST | /analyze | Run analysis |
| GET | /analysis/<id> | View result |
| GET | /analysis/<id>/download | Download PDF |
| GET | /candidate/history | Analysis history |
| GET | /candidate/recommendations | Job recommendations |
| GET | /candidate/profile | User profile |
| GET | /recruiter/dashboard | Recruiter dashboard |
| GET | /recruiter/jobs | Manage jobs |
| GET/POST | /recruiter/jobs/new | Create job |
| GET/POST | /recruiter/jobs/<id>/edit | Edit job |
| POST | /recruiter/jobs/<id>/delete | Delete job |
| POST | /recruiter/jobs/<id>/toggle | Activate/deactivate |
| GET | /recruiter/jobs/<id>/ranking | Candidate ranking |
| GET | /recruiter/candidates | All candidates |
| GET | /recruiter/candidates/<id> | Candidate detail |

---

## Future Scope

- LinkedIn profile import
- Resume version comparison
- Email notifications on new job matches
- Admin panel for platform management
- Advanced NLP with sentence transformers
- Resume anonymisation to reduce bias
- Resume template builder
- API endpoint for third-party integrations
- Multi-language resume support

---

## Academic Notes

- Project developed as MCA Semester IV Major Project at GLA University CDOE
- All test results are from actual pytest runs — not fabricated
- Accuracy metrics are not claimed — system is a demonstration tool
- No personal data from real candidates is included
- The system does not make hiring decisions autonomously

---

*AI-Powered Resume Screening & Job Matching System — GLA University CDOE — MCA Semester IV*


## Use Recruiter and Candidate in two tabs of the same Chrome

Flask-Login normally stores one signed-in identity per browser session. Chrome tabs in the same browser profile share cookies, so logging in as a second user on the same hostname replaces the first login.

For two independent sessions in the same Chrome profile, open the application using **different hostnames** (their host-only cookies are separate):

- **Recruiter tab:** http://localhost:5000
- **Candidate tab:** http://127.0.0.1:5000

You can reverse these assignments. Keep each account on its own hostname; do not switch a tab between `localhost` and `127.0.0.1`. Both addresses reach the same local Flask app and database. The app is configured to listen on `0.0.0.0:5000` so both hostnames work.

This approach keeps the standard Flask-Login security model and avoids putting authentication tokens in URLs or implementing custom per-tab authentication. Logging out on one hostname does not log out the other.
