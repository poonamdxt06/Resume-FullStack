"""
models.py
Database models for AI-Powered Resume Screening & Job Matching System
GLA University — MCA Semester IV Major Project
"""

import json
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class User(UserMixin, db.Model):
    """Registered user — either a candidate or a recruiter/admin."""
    __tablename__ = "user"

    id            = db.Column(db.Integer, primary_key=True)
    name          = db.Column(db.String(100), nullable=False)
    email         = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role          = db.Column(db.String(20), default="candidate")  # 'candidate' | 'recruiter'
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    resumes   = db.relationship("Resume",   backref="owner",   lazy=True, cascade="all, delete-orphan")
    jobs      = db.relationship("Job",      backref="creator", lazy=True, cascade="all, delete-orphan")
    analyses  = db.relationship("Analysis", backref="user",    lazy=True, cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def is_recruiter(self):
        return self.role == "recruiter"

    def is_candidate(self):
        return self.role == "candidate"

    def __repr__(self):
        return f"<User {self.email} ({self.role})>"


class Resume(db.Model):
    """Uploaded candidate resume with extracted information."""
    __tablename__ = "resume"

    id              = db.Column(db.Integer, primary_key=True)
    user_id         = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    filename        = db.Column(db.String(200), nullable=False)
    extracted_text  = db.Column(db.Text, default="")
    candidate_name  = db.Column(db.String(100), default="Not detected")
    candidate_email = db.Column(db.String(120), default="Not detected")
    candidate_phone = db.Column(db.String(30),  default="Not detected")
    # Stored as JSON strings
    skills_json         = db.Column(db.Text, default="[]")
    education_json      = db.Column(db.Text, default="[]")
    experience_json     = db.Column(db.Text, default="[]")
    projects_json       = db.Column(db.Text, default="[]")
    certifications_json = db.Column(db.Text, default="[]")
    uploaded_at     = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationship
    analyses = db.relationship("Analysis", backref="resume", lazy=True, cascade="all, delete-orphan")

    # ── JSON helpers ──────────────────────────────────
    @property
    def skills(self):
        return json.loads(self.skills_json or "[]")

    @skills.setter
    def skills(self, value):
        self.skills_json = json.dumps(value)

    @property
    def education(self):
        return json.loads(self.education_json or "[]")

    @education.setter
    def education(self, value):
        self.education_json = json.dumps(value)

    @property
    def experience(self):
        return json.loads(self.experience_json or "[]")

    @experience.setter
    def experience(self, value):
        self.experience_json = json.dumps(value)

    @property
    def projects(self):
        return json.loads(self.projects_json or "[]")

    @projects.setter
    def projects(self, value):
        self.projects_json = json.dumps(value)

    @property
    def certifications(self):
        return json.loads(self.certifications_json or "[]")

    @certifications.setter
    def certifications(self, value):
        self.certifications_json = json.dumps(value)

    def __repr__(self):
        return f"<Resume {self.filename} user={self.user_id}>"


class Job(db.Model):
    """Job posting created by a recruiter."""
    __tablename__ = "job"

    id               = db.Column(db.Integer, primary_key=True)
    created_by       = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    title            = db.Column(db.String(200), nullable=False)
    company          = db.Column(db.String(200), nullable=False)
    description      = db.Column(db.Text, nullable=False)
    required_skills_json  = db.Column(db.Text, default="[]")
    preferred_skills_json = db.Column(db.Text, default="[]")
    education_req    = db.Column(db.String(200), default="Not specified")
    experience_req   = db.Column(db.String(100), default="Not specified")
    location         = db.Column(db.String(100), default="Not specified")
    employment_type  = db.Column(db.String(50),  default="Full-time")
    is_active        = db.Column(db.Boolean, default=True)
    created_at       = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationship
    analyses = db.relationship("Analysis", backref="job", lazy=True, cascade="all, delete-orphan")

    @property
    def required_skills(self):
        return json.loads(self.required_skills_json or "[]")

    @required_skills.setter
    def required_skills(self, value):
        self.required_skills_json = json.dumps(value)

    @property
    def preferred_skills(self):
        return json.loads(self.preferred_skills_json or "[]")

    @preferred_skills.setter
    def preferred_skills(self, value):
        self.preferred_skills_json = json.dumps(value)

    def __repr__(self):
        return f"<Job '{self.title}' @ {self.company}>"


class Analysis(db.Model):
    """Stored result of a resume-vs-job matching analysis."""
    __tablename__ = "analysis"

    id               = db.Column(db.Integer, primary_key=True)
    resume_id        = db.Column(db.Integer, db.ForeignKey("resume.id"), nullable=False)
    job_id           = db.Column(db.Integer, db.ForeignKey("job.id"),    nullable=False)
    user_id          = db.Column(db.Integer, db.ForeignKey("user.id"),   nullable=False)
    # Score components (all 0–100)
    text_similarity  = db.Column(db.Float, default=0.0)
    skill_score      = db.Column(db.Float, default=0.0)
    keyword_score    = db.Column(db.Float, default=0.0)
    content_score    = db.Column(db.Float, default=0.0)
    experience_score = db.Column(db.Float, default=0.0)
    education_score  = db.Column(db.Float, default=0.0)
    final_score      = db.Column(db.Float, default=0.0)
    # Role detection
    resume_role      = db.Column(db.String(100), default="Not detected")
    job_role         = db.Column(db.String(100), default="Not detected")
    role_confidence  = db.Column(db.Integer, default=0)
    # JSON result fields
    matching_skills_json  = db.Column(db.Text, default="[]")
    missing_skills_json   = db.Column(db.Text, default="[]")
    missing_keywords_json = db.Column(db.Text, default="[]")
    suggestions_json      = db.Column(db.Text, default="[]")
    resources_json        = db.Column(db.Text, default="[]")
    created_at       = db.Column(db.DateTime, default=datetime.utcnow)

    @property
    def matching_skills(self):
        return json.loads(self.matching_skills_json or "[]")

    @matching_skills.setter
    def matching_skills(self, value):
        self.matching_skills_json = json.dumps(value)

    @property
    def missing_skills(self):
        return json.loads(self.missing_skills_json or "[]")

    @missing_skills.setter
    def missing_skills(self, value):
        self.missing_skills_json = json.dumps(value)

    @property
    def missing_keywords(self):
        return json.loads(self.missing_keywords_json or "[]")

    @missing_keywords.setter
    def missing_keywords(self, value):
        self.missing_keywords_json = json.dumps(value)

    @property
    def suggestions(self):
        return json.loads(self.suggestions_json or "[]")

    @suggestions.setter
    def suggestions(self, value):
        self.suggestions_json = json.dumps(value)

    @property
    def resources(self):
        return json.loads(self.resources_json or "[]")

    @resources.setter
    def resources(self, value):
        self.resources_json = json.dumps(value)

    @property
    def score_label(self):
        if self.final_score >= 75:
            return "Excellent Match"
        elif self.final_score >= 50:
            return "Good Match"
        elif self.final_score >= 25:
            return "Fair Match"
        return "Low Match"

    @property
    def score_color(self):
        if self.final_score >= 75:
            return "green"
        elif self.final_score >= 50:
            return "yellow"
        elif self.final_score >= 25:
            return "orange"
        return "red"

    def __repr__(self):
        return f"<Analysis resume={self.resume_id} job={self.job_id} score={self.final_score}>"


class Application(db.Model):
    """A candidate's application to a recruiter-owned job posting."""
    __tablename__ = "application"
    __table_args__ = (db.UniqueConstraint("candidate_id", "job_id", name="uq_application_candidate_job"),)

    id = db.Column(db.Integer, primary_key=True)
    candidate_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    job_id = db.Column(db.Integer, db.ForeignKey("job.id"), nullable=False, index=True)
    resume_id = db.Column(db.Integer, db.ForeignKey("resume.id"), nullable=False)
    status = db.Column(db.String(30), nullable=False, default="Applied")
    applied_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<Application candidate={self.candidate_id} job={self.job_id} status={self.status}>"
