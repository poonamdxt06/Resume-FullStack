"""
app.py
AI-Powered Resume Screening & Job Matching System
GLA University — Centre for Distance and Online Education
MCA Semester IV Major Project

Run:
    python app.py
    Then open http://127.0.0.1:5000
"""

import os
import json
import re
import unicodedata
from datetime import datetime
from werkzeug.utils import secure_filename
from flask import (Flask, render_template, request, redirect,
                   url_for, flash, session, send_file, abort)
from flask_login import (LoginManager, login_user, logout_user,
                          login_required, current_user)
from flask_cors import CORS
from models import db, User, Resume, Job, Analysis
from nlp_engine import (
    extract_text_from_pdf, extract_skills, extract_candidate_info,
    extract_sections, run_full_analysis, recommend_jobs
)
from pdf_generator import generate_pdf_report

# ─────────────────────────────────────────────────────────────────────────────
# APP CONFIGURATION
# ─────────────────────────────────────────────────────────────────────────────

BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR  = os.path.join(BASE_DIR, "uploads")
DB_PATH     = os.path.join(BASE_DIR, "database.db")
MAX_MB      = 10

os.makedirs(UPLOAD_DIR, exist_ok=True)

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": ["http://localhost:5173", "http://127.0.0.1:5173"]}}, supports_credentials=False)
app.config["SECRET_KEY"]                  = os.environ.get("SECRET_KEY", "dev-only-change-this-secret")
app.config["UPLOAD_FOLDER"] = UPLOAD_DIR
app.config["SQLALCHEMY_DATABASE_URI"]     = f"sqlite:///{DB_PATH}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["MAX_CONTENT_LENGTH"]          = MAX_MB * 1024 * 1024

db.init_app(app)

login_manager = LoginManager(app)
login_manager.login_view     = "login"
login_manager.login_message  = "Please log in to access this page."
login_manager.login_message_category = "warning"


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# ─────────────────────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────────────────────

ALLOWED_EXT = {"pdf"}

def allowed_file(filename):
    return ("." in filename and
            filename.rsplit(".", 1)[1].lower() in ALLOWED_EXT)


def safe_save_pdf(file_obj, user_id):
    """Save uploaded PDF to uploads/ with a safe unique filename."""
    original = secure_filename(file_obj.filename)
    timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
    filename  = f"u{user_id}_{timestamp}_{original}"
    filepath  = os.path.join(UPLOAD_DIR, filename)
    file_obj.save(filepath)
    return filename, filepath


def _candidate_required(fn):
    """Decorator: redirect recruiter away from candidate pages."""
    from functools import wraps
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if current_user.is_recruiter():
            flash("This page is for candidates only.", "warning")
            return redirect(url_for("recruiter_dashboard"))
        return fn(*args, **kwargs)
    return wrapper


def _recruiter_required(fn):
    """Decorator: redirect candidates away from recruiter pages."""
    from functools import wraps
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not current_user.is_recruiter():
            flash("This page is for recruiters only.", "warning")
            return redirect(url_for("candidate_dashboard"))
        return fn(*args, **kwargs)
    return wrapper


# ─────────────────────────────────────────────────────────────────────────────
# PUBLIC ROUTES
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/")
def landing():
    """Public landing page."""
    if current_user.is_authenticated:
        if current_user.is_recruiter():
            return redirect(url_for("recruiter_dashboard"))
        return redirect(url_for("candidate_dashboard"))
    job_count      = Job.query.filter_by(is_active=True).count()
    analysis_count = Analysis.query.count()
    return render_template("landing.html",
                           job_count=job_count,
                           analysis_count=analysis_count)


# ─────────────────────────────────────────────────────────────────────────────
# AUTHENTICATION
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("landing"))

    if request.method == "POST":
        name     = request.form.get("name", "").strip()
        email    = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm  = request.form.get("confirm_password", "")
        role     = request.form.get("role", "candidate")

        # Validation
        if not all([name, email, password, confirm]):
            flash("All fields are required.", "error")
            return render_template("auth/register.html")
        if len(password) < 6:
            flash("Password must be at least 6 characters.", "error")
            return render_template("auth/register.html")
        if password != confirm:
            flash("Passwords do not match.", "error")
            return render_template("auth/register.html")
        if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            flash("Invalid email address.", "error")
            return render_template("auth/register.html")
        if role not in ("candidate", "recruiter"):
            role = "candidate"

        if User.query.filter_by(email=email).first():
            flash("An account with this email already exists.", "error")
            return render_template("auth/register.html")

        user = User(name=name, email=email, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        login_user(user)
        flash(f"Welcome, {user.name}! Your account has been created.", "success")
        if user.is_recruiter():
            return redirect(url_for("recruiter_dashboard"))
        return redirect(url_for("candidate_dashboard"))

    return render_template("auth/register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("landing"))

    if request.method == "POST":
        email    = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        remember = bool(request.form.get("remember"))

        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            flash("Invalid email or password.", "error")
            return render_template("auth/login.html")

        login_user(user, remember=remember)
        next_page = request.args.get("next")
        flash(f"Welcome back, {user.name}!", "success")
        if next_page:
            return redirect(next_page)
        if user.is_recruiter():
            return redirect(url_for("recruiter_dashboard"))
        return redirect(url_for("candidate_dashboard"))

    return render_template("auth/login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("landing"))


# ─────────────────────────────────────────────────────────────────────────────
# CANDIDATE — DASHBOARD
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/candidate/dashboard")
@login_required
@_candidate_required
def candidate_dashboard():
    resumes   = Resume.query.filter_by(user_id=current_user.id)\
                            .order_by(Resume.uploaded_at.desc()).all()
    analyses  = Analysis.query.filter_by(user_id=current_user.id)\
                              .order_by(Analysis.created_at.desc()).limit(5).all()
    # Stats
    avg_score   = 0.0
    best_analysis = None
    if analyses:
        scores    = [a.final_score for a in analyses]
        avg_score = round(sum(scores) / len(scores), 1)
        best_analysis = max(analyses, key=lambda a: a.final_score)

    total_analyses = Analysis.query.filter_by(user_id=current_user.id).count()
    latest_resume  = resumes[0] if resumes else None
    skill_count    = len(latest_resume.skills) if latest_resume else 0

    return render_template("candidate/dashboard.html",
                           resumes=resumes,
                           recent_analyses=analyses,
                           avg_score=avg_score,
                           best_analysis=best_analysis,
                           total_analyses=total_analyses,
                           latest_resume=latest_resume,
                           skill_count=skill_count)


# ─────────────────────────────────────────────────────────────────────────────
# CANDIDATE — RESUME MANAGEMENT
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/candidate/upload", methods=["GET", "POST"])
@login_required
@_candidate_required
def upload_resume():
    if request.method == "POST":
        if "resume" not in request.files:
            flash("No file selected.", "error")
            return redirect(request.url)

        file = request.files["resume"]
        if not file or file.filename == "":
            flash("No file selected.", "error")
            return redirect(request.url)
        if not allowed_file(file.filename):
            flash("Only PDF files are supported.", "error")
            return redirect(request.url)

        try:
            filename, filepath = safe_save_pdf(file, current_user.id)

            # Extract text
            with open(filepath, "rb") as f:
                resume_text = extract_text_from_pdf(f)

            if not resume_text.strip():
                os.remove(filepath)
                flash("Could not extract text from the PDF. "
                      "Please ensure it is not a scanned image.", "error")
                return redirect(request.url)

            # Extract information
            info     = extract_candidate_info(resume_text)
            sections = extract_sections(resume_text)
            skills   = extract_skills(resume_text)

            # Save to DB
            resume = Resume(
                user_id         = current_user.id,
                filename        = filename,
                extracted_text  = resume_text,
                candidate_name  = info["name"],
                candidate_email = info["email"],
                candidate_phone = info["phone"],
            )
            resume.skills         = skills
            resume.education      = sections.get("education", [])
            resume.experience     = sections.get("experience", [])
            resume.projects       = sections.get("projects", [])
            resume.certifications = sections.get("certifications", [])

            db.session.add(resume)
            db.session.commit()

            flash(f"Resume uploaded successfully! "
                  f"Detected {len(skills)} skills.", "success")
            return redirect(url_for("view_resume", resume_id=resume.id))

        except Exception as e:
            flash(f"Upload failed: {str(e)}", "error")
            return redirect(request.url)

    return render_template("candidate/upload.html")


@app.route("/candidate/resume/<int:resume_id>")
@login_required
@_candidate_required
def view_resume(resume_id):
    resume = Resume.query.filter_by(
        id=resume_id, user_id=current_user.id).first_or_404()
    analyses = Analysis.query.filter_by(resume_id=resume_id)\
                             .order_by(Analysis.created_at.desc()).all()
    return render_template("candidate/resume_detail.html",
                           resume=resume, analyses=analyses)


@app.route("/candidate/resume/<int:resume_id>/delete", methods=["POST"])
@login_required
@_candidate_required
def delete_resume(resume_id):
    resume = Resume.query.filter_by(
        id=resume_id, user_id=current_user.id).first_or_404()
    # Remove file
    filepath = os.path.join(UPLOAD_DIR, resume.filename)
    if os.path.exists(filepath):
        os.remove(filepath)
    db.session.delete(resume)
    db.session.commit()
    flash("Resume deleted.", "info")
    return redirect(url_for("candidate_dashboard"))


# ─────────────────────────────────────────────────────────────────────────────
# CANDIDATE — JOB BROWSING & ANALYSIS
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/jobs")
@login_required
def browse_jobs():
    search = request.args.get("search", "").strip()
    etype  = request.args.get("type", "")
    query  = Job.query.filter_by(is_active=True)
    if search:
        query = query.filter(
            db.or_(
                Job.title.ilike(f"%{search}%"),
                Job.company.ilike(f"%{search}%"),
                Job.description.ilike(f"%{search}%")
            )
        )
    if etype:
        query = query.filter_by(employment_type=etype)
    jobs = query.order_by(Job.created_at.desc()).all()
    types = db.session.query(Job.employment_type).distinct().all()
    types = [t[0] for t in types if t[0]]
    return render_template("candidate/jobs.html",
                           jobs=jobs, search=search,
                           selected_type=etype, types=types)


@app.route("/jobs/<int:job_id>")
@login_required
def job_detail(job_id):
    job = Job.query.filter_by(id=job_id, is_active=True).first_or_404()
    resumes = []
    if current_user.is_candidate():
        resumes = Resume.query.filter_by(user_id=current_user.id)\
                              .order_by(Resume.uploaded_at.desc()).all()
    return render_template("candidate/job_detail.html",
                           job=job, resumes=resumes)


@app.route("/analyze", methods=["POST"])
@login_required
@_candidate_required
def analyze():
    """Run NLP analysis between a selected resume and job."""
    resume_id = request.form.get("resume_id", type=int)
    job_id    = request.form.get("job_id",    type=int)

    if not resume_id or not job_id:
        flash("Please select both a resume and a job.", "error")
        return redirect(url_for("browse_jobs"))

    resume = Resume.query.filter_by(
        id=resume_id, user_id=current_user.id).first_or_404()
    job    = Job.query.filter_by(id=job_id, is_active=True).first_or_404()

    if not resume.extracted_text.strip():
        flash("Resume has no extractable text. Please re-upload.", "error")
        return redirect(url_for("browse_jobs"))

    try:
        result = run_full_analysis(resume.extracted_text, job)

        analysis = Analysis(
            resume_id        = resume.id,
            job_id           = job.id,
            user_id          = current_user.id,
            text_similarity  = result["text_similarity"],
            skill_score      = result["skill_score"],
            keyword_score    = result["keyword_score"],
            content_score    = result["content_score"],
            experience_score = result["experience_score"],
            education_score  = result["education_score"],
            final_score      = result["final_score"],
            resume_role      = result["resume_role"],
            job_role         = result["job_role"],
            role_confidence  = result["role_confidence"],
        )
        analysis.matching_skills  = result["matching_skills"]
        analysis.missing_skills   = result["missing_skills"]
        analysis.missing_keywords = result["missing_keywords"]
        analysis.suggestions      = result["suggestions"]
        analysis.resources        = result["resources"]

        db.session.add(analysis)
        db.session.commit()

        return redirect(url_for("analysis_result", analysis_id=analysis.id))

    except Exception as e:
        flash(f"Analysis failed: {str(e)}", "error")
        return redirect(url_for("job_detail", job_id=job_id))


@app.route("/analysis/<int:analysis_id>")
@login_required
def analysis_result(analysis_id):
    analysis = Analysis.query.get_or_404(analysis_id)
    # Allow recruiter to view any; candidate only their own
    if current_user.is_candidate() and analysis.user_id != current_user.id:
        abort(403)
    resume = analysis.resume
    job    = analysis.job
    return render_template("candidate/analysis.html",
                           analysis=analysis, resume=resume, job=job)


@app.route("/analysis/<int:analysis_id>/download")
@login_required
def download_report(analysis_id):
    analysis = Analysis.query.get_or_404(analysis_id)
    if current_user.is_candidate() and analysis.user_id != current_user.id:
        abort(403)
    resume = analysis.resume
    job    = analysis.job
    try:
        buffer = generate_pdf_report(
            analysis, resume, job, candidate_name=resume.candidate_name
        )
        return send_file(buffer, as_attachment=True,
                         download_name=f"analysis_report_{analysis_id}.pdf",
                         mimetype="application/pdf")
    except Exception as e:
        flash(f"PDF generation failed: {str(e)}", "error")
        return redirect(url_for("analysis_result", analysis_id=analysis_id))


# ─────────────────────────────────────────────────────────────────────────────
# CANDIDATE — HISTORY & RECOMMENDATIONS
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/candidate/history")
@login_required
@_candidate_required
def analysis_history():
    analyses = Analysis.query.filter_by(user_id=current_user.id)\
                             .order_by(Analysis.created_at.desc()).all()
    return render_template("candidate/history.html", analyses=analyses)


@app.route("/candidate/recommendations")
@login_required
@_candidate_required
def recommendations():
    resumes = Resume.query.filter_by(user_id=current_user.id)\
                          .order_by(Resume.uploaded_at.desc()).all()
    if not resumes:
        flash("Please upload a resume first.", "warning")
        return redirect(url_for("upload_resume"))

    latest_resume = resumes[0]
    jobs = Job.query.filter_by(is_active=True).all()

    recs = []
    if jobs and latest_resume.extracted_text:
        recs = recommend_jobs(latest_resume.extracted_text, jobs, top_n=10)

    return render_template("candidate/recommendations.html",
                           recommendations=recs,
                           resume=latest_resume)


@app.route("/candidate/profile")
@login_required
def profile():
    resume_count   = Resume.query.filter_by(user_id=current_user.id).count()
    analysis_count = Analysis.query.filter_by(user_id=current_user.id).count()
    return render_template("candidate/profile.html",
                           resume_count=resume_count,
                           analysis_count=analysis_count)


# ─────────────────────────────────────────────────────────────────────────────
# RECRUITER — DASHBOARD
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/recruiter/dashboard")
@login_required
@_recruiter_required
def recruiter_dashboard():
    total_jobs      = Job.query.filter_by(created_by=current_user.id).count()
    total_candidates = User.query.filter_by(role="candidate").count()
    total_resumes   = Resume.query.count()
    total_analyses  = Analysis.query.count()

    # Average final score across all analyses
    all_scores = db.session.query(Analysis.final_score).all()
    avg_score  = round(sum(s[0] for s in all_scores) / len(all_scores), 1) \
                 if all_scores else 0.0

    # My jobs
    my_jobs = Job.query.filter_by(created_by=current_user.id)\
                       .order_by(Job.created_at.desc()).limit(5).all()

    # Recent analyses across all jobs
    recent_analyses = Analysis.query.order_by(Analysis.created_at.desc()).limit(8).all()

    # Most common skills across all resumes
    all_resumes = Resume.query.all()
    skill_freq  = {}
    for r in all_resumes:
        for sk in r.skills:
            skill_freq[sk] = skill_freq.get(sk, 0) + 1
    top_skills = sorted(skill_freq.items(), key=lambda x: x[1], reverse=True)[:10]

    return render_template("recruiter/dashboard.html",
                           total_jobs=total_jobs,
                           total_candidates=total_candidates,
                           total_resumes=total_resumes,
                           total_analyses=total_analyses,
                           avg_score=avg_score,
                           my_jobs=my_jobs,
                           recent_analyses=recent_analyses,
                           top_skills=top_skills)


# ─────────────────────────────────────────────────────────────────────────────
# RECRUITER — JOB MANAGEMENT
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/recruiter/jobs")
@login_required
@_recruiter_required
def recruiter_jobs():
    jobs = Job.query.filter_by(created_by=current_user.id)\
                    .order_by(Job.created_at.desc()).all()
    return render_template("recruiter/jobs.html", jobs=jobs)


@app.route("/recruiter/jobs/new", methods=["GET", "POST"])
@login_required
@_recruiter_required
def create_job():
    if request.method == "POST":
        title       = request.form.get("title", "").strip()
        company     = request.form.get("company", "").strip()
        description = request.form.get("description", "").strip()
        req_skills  = request.form.get("required_skills", "").strip()
        pref_skills = request.form.get("preferred_skills", "").strip()
        edu_req     = request.form.get("education_req", "").strip()
        exp_req     = request.form.get("experience_req", "").strip()
        location    = request.form.get("location", "").strip()
        emp_type    = request.form.get("employment_type", "Full-time").strip()

        if not all([title, company, description]):
            flash("Title, company, and description are required.", "error")
            return render_template("recruiter/job_form.html", job=None,
                                   form_data=request.form)

        # Parse skills from comma-separated string
        req_list  = [s.strip().title() for s in req_skills.split(",")  if s.strip()]
        pref_list = [s.strip().title() for s in pref_skills.split(",") if s.strip()]

        job = Job(
            created_by     = current_user.id,
            title          = title,
            company        = company,
            description    = description,
            education_req  = edu_req  or "Not specified",
            experience_req = exp_req  or "Not specified",
            location       = location or "Not specified",
            employment_type= emp_type,
        )
        job.required_skills  = req_list
        job.preferred_skills = pref_list

        db.session.add(job)
        db.session.commit()
        flash(f"Job '{title}' created successfully.", "success")
        return redirect(url_for("recruiter_jobs"))

    return render_template("recruiter/job_form.html", job=None, form_data={})


@app.route("/recruiter/jobs/<int:job_id>/edit", methods=["GET", "POST"])
@login_required
@_recruiter_required
def edit_job(job_id):
    job = Job.query.filter_by(id=job_id, created_by=current_user.id).first_or_404()

    if request.method == "POST":
        job.title          = request.form.get("title", "").strip() or job.title
        job.company        = request.form.get("company", "").strip() or job.company
        job.description    = request.form.get("description", "").strip() or job.description
        job.education_req  = request.form.get("education_req", "").strip() or "Not specified"
        job.experience_req = request.form.get("experience_req", "").strip() or "Not specified"
        job.location       = request.form.get("location", "").strip() or "Not specified"
        job.employment_type= request.form.get("employment_type", "Full-time").strip()

        req_skills  = request.form.get("required_skills", "")
        pref_skills = request.form.get("preferred_skills", "")
        job.required_skills  = [s.strip().title() for s in req_skills.split(",")  if s.strip()]
        job.preferred_skills = [s.strip().title() for s in pref_skills.split(",") if s.strip()]

        db.session.commit()
        flash("Job updated successfully.", "success")
        return redirect(url_for("recruiter_jobs"))

    return render_template("recruiter/job_form.html", job=job, form_data={})


@app.route("/recruiter/jobs/<int:job_id>/delete", methods=["POST"])
@login_required
@_recruiter_required
def delete_job(job_id):
    job = Job.query.filter_by(id=job_id, created_by=current_user.id).first_or_404()
    db.session.delete(job)
    db.session.commit()
    flash(f"Job '{job.title}' deleted.", "info")
    return redirect(url_for("recruiter_jobs"))


@app.route("/recruiter/jobs/<int:job_id>/toggle", methods=["POST"])
@login_required
@_recruiter_required
def toggle_job(job_id):
    job = Job.query.filter_by(id=job_id, created_by=current_user.id).first_or_404()
    job.is_active = not job.is_active
    db.session.commit()
    status = "activated" if job.is_active else "deactivated"
    flash(f"Job '{job.title}' {status}.", "success")
    return redirect(url_for("recruiter_jobs"))


# ─────────────────────────────────────────────────────────────────────────────
# RECRUITER — CANDIDATE SCREENING & RANKING
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/recruiter/jobs/<int:job_id>/ranking")
@login_required
@_recruiter_required
def candidate_ranking(job_id):
    job = Job.query.get_or_404(job_id)
    # Get all analyses for this job, sorted by final score
    analyses = Analysis.query.filter_by(job_id=job_id)\
                             .order_by(Analysis.final_score.desc()).all()
    return render_template("recruiter/ranking.html",
                           job=job, analyses=analyses)


@app.route("/recruiter/candidates")
@login_required
@_recruiter_required
def all_candidates():
    search = request.args.get("search", "").strip()
    query  = User.query.filter_by(role="candidate")
    if search:
        query = query.filter(
            db.or_(
                User.name.ilike(f"%{search}%"),
                User.email.ilike(f"%{search}%")
            )
        )
    candidates = query.order_by(User.created_at.desc()).all()
    return render_template("recruiter/candidates.html",
                           candidates=candidates, search=search)


@app.route("/recruiter/candidates/<int:user_id>")
@login_required
@_recruiter_required
def candidate_detail(user_id):
    candidate = User.query.filter_by(id=user_id, role="candidate").first_or_404()
    resumes   = Resume.query.filter_by(user_id=user_id)\
                            .order_by(Resume.uploaded_at.desc()).all()
    analyses  = Analysis.query.filter_by(user_id=user_id)\
                              .order_by(Analysis.final_score.desc()).all()
    return render_template("recruiter/candidate_detail.html",
                           candidate=candidate, resumes=resumes,
                           analyses=analyses)


# ─────────────────────────────────────────────────────────────────────────────
# ERROR HANDLERS
# ─────────────────────────────────────────────────────────────────────────────

@app.errorhandler(404)
def page_not_found(e):
    return render_template("errors/404.html"), 404


@app.errorhandler(403)
def forbidden(e):
    return render_template("errors/403.html"), 403


@app.errorhandler(413)
def too_large(e):
    flash("File too large. Maximum size is 10 MB.", "error")
    return redirect(url_for("upload_resume"))


@app.errorhandler(500)
def server_error(e):
    return render_template("errors/500.html"), 500


# ─────────────────────────────────────────────────────────────────────────────
# INITIALISE DATABASE & SEED DEMO DATA
# ─────────────────────────────────────────────────────────────────────────────

def seed_demo_data():
    """Create demo accounts and sample jobs if the DB is empty."""
    if User.query.first():
        return  # Already seeded

    # Demo recruiter
    recruiter = User(name="Demo Recruiter", email="recruiter@demo.com", role="recruiter")
    recruiter.set_password("password123")
    db.session.add(recruiter)
    db.session.flush()

    # Demo candidate
    candidate = User(name="Demo Candidate", email="candidate@demo.com", role="candidate")
    candidate.set_password("password123")
    db.session.add(candidate)
    db.session.flush()

    # Sample jobs
    sample_jobs = [
        {
            "title": "Data Analyst",
            "company": "TechCorp Solutions",
            "description": (
                "We are looking for a skilled Data Analyst to join our analytics team. "
                "The ideal candidate will have strong SQL skills, experience with Python "
                "and Pandas for data manipulation, and proficiency in Power BI or Tableau "
                "for building dashboards and reports. Responsibilities include ETL pipeline "
                "management, KPI tracking, data cleaning, and stakeholder reporting. "
                "Experience with Excel, statistics, and data visualization required."
            ),
            "required_skills": ["SQL", "Python", "Pandas", "Power Bi", "Excel", "Tableau"],
            "preferred_skills": ["Dax", "Airflow", "Statistics"],
            "education_req": "B.Tech / BCA / B.Sc in Computer Science or related field",
            "experience_req": "2+ years",
            "location": "Bengaluru, India",
            "employment_type": "Full-time",
        },
        {
            "title": "Python Backend Developer",
            "company": "InnoSoft Technologies",
            "description": (
                "Seeking an experienced Backend Developer proficient in Python and Flask or Django. "
                "You will design and build RESTful APIs, manage PostgreSQL databases, "
                "implement authentication systems, and deploy applications using Docker and CI/CD. "
                "Experience with Git, GitHub, and Agile/Scrum methodology is required. "
                "Knowledge of Redis, microservices architecture, and AWS or Azure is a plus."
            ),
            "required_skills": ["Python", "Flask", "Django", "Postgresql", "Rest", "Git", "Docker"],
            "preferred_skills": ["Redis", "Aws", "Kubernetes"],
            "education_req": "B.Tech / MCA in Computer Science",
            "experience_req": "3+ years",
            "location": "Remote",
            "employment_type": "Full-time",
        },
        {
            "title": "Machine Learning Engineer",
            "company": "AI Research Labs",
            "description": (
                "We are hiring a Machine Learning Engineer to develop and deploy ML models "
                "for NLP and computer vision use cases. You will work with TensorFlow, PyTorch, "
                "and Scikit-learn to train, evaluate, and optimize models. Experience with "
                "deep learning, feature engineering, and MLOps pipelines is essential. "
                "Knowledge of BERT, Transformers, and XGBoost is preferred."
            ),
            "required_skills": ["Machine Learning", "Python", "Tensorflow", "Scikit-Learn",
                                 "Deep Learning", "Nlp"],
            "preferred_skills": ["Pytorch", "Bert", "Xgboost", "Mlops"],
            "education_req": "M.Tech / MCA / M.Sc in AI or Computer Science",
            "experience_req": "2+ years",
            "location": "Hyderabad, India",
            "employment_type": "Full-time",
        },
        {
            "title": "Full Stack Web Developer",
            "company": "Digital Dynamics",
            "description": (
                "Looking for a Full Stack Developer with strong React.js and Node.js skills. "
                "You will build responsive web applications, design REST APIs, manage MongoDB "
                "databases, and implement authentication using JWT. "
                "Proficiency in HTML, CSS, JavaScript, and TypeScript required. "
                "Experience with Git, GitHub, and Agile development workflows expected."
            ),
            "required_skills": ["React", "Nodejs", "Javascript", "Html", "Css",
                                 "Mongodb", "Rest", "Git"],
            "preferred_skills": ["Typescript", "Docker", "Aws"],
            "education_req": "B.Tech / BCA / B.Sc in Computer Science",
            "experience_req": "1–3 years",
            "location": "Mumbai, India",
            "employment_type": "Full-time",
        },
        {
            "title": "Junior Software Developer",
            "company": "StartupHub India",
            "description": (
                "Entry-level position for a Software Developer with knowledge of "
                "programming fundamentals, object-oriented design, and data structures. "
                "Experience with Java or Python required. Knowledge of Git, debugging, "
                "and software testing expected. Agile and Scrum experience is a plus. "
                "Fresh graduates with strong project work are encouraged to apply."
            ),
            "required_skills": ["Java", "Python", "Git", "Sql"],
            "preferred_skills": ["Agile", "Scrum", "Docker"],
            "education_req": "B.Tech / BCA / MCA",
            "experience_req": "0–1 years (Fresher welcome)",
            "location": "Noida, India",
            "employment_type": "Full-time",
        },
    ]

    for jdata in sample_jobs:
        job = Job(
            created_by     = recruiter.id,
            title          = jdata["title"],
            company        = jdata["company"],
            description    = jdata["description"],
            education_req  = jdata["education_req"],
            experience_req = jdata["experience_req"],
            location       = jdata["location"],
            employment_type= jdata["employment_type"],
        )
        job.required_skills  = jdata["required_skills"]
        job.preferred_skills = jdata["preferred_skills"]
        db.session.add(job)

    db.session.commit()
    print("✅ Demo data seeded — recruiter@demo.com / candidate@demo.com (password: password123)")


from api import api as api_blueprint
app.register_blueprint(api_blueprint)

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        seed_demo_data()
    app.run(host="0.0.0.0", port=5000, debug=True)
