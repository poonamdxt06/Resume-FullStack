"""Versioned REST API for the React ResumeAI client.
Authentication tokens are held in sessionStorage by the SPA, making each browser tab independent.
"""
from functools import wraps
from datetime import datetime
from flask import Blueprint, request, jsonify, current_app, send_file
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash
from models import db, User, Resume, Job, Analysis, Application
from nlp_engine import extract_text_from_pdf, extract_candidate_info, extract_sections, extract_skills, run_full_analysis, recommend_jobs
import os, re

api = Blueprint('api_v1', __name__, url_prefix='/api/v1')

def _serializer():
    return URLSafeTimedSerializer(current_app.config['SECRET_KEY'], salt='resumeai-tab-auth-v1')

def _issue_token(user):
    return _serializer().dumps({'uid': user.id, 'role': user.role})

def _current_user():
    header = request.headers.get('Authorization', '')
    if not header.startswith('Bearer '): return None
    try:
        data = _serializer().loads(header[7:], max_age=60*60*24*7)
        user = db.session.get(User, int(data['uid']))
        if user and user.role == data.get('role'): return user
    except (BadSignature, SignatureExpired, ValueError, TypeError):
        return None
    return None

def auth_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        user = _current_user()
        if not user: return jsonify(error='Authentication required. Please sign in again.'), 401
        request.api_user = user
        return fn(*args, **kwargs)
    return wrapped

def role_required(*roles):
    def deco(fn):
        @wraps(fn)
        @auth_required
        def wrapped(*args, **kwargs):
            if request.api_user.role not in roles: return jsonify(error='You do not have permission for this action.'), 403
            return fn(*args, **kwargs)
        return wrapped
    return deco

def user_json(u): return {'id':u.id,'name':u.name,'email':u.email,'role':u.role,'created_at':u.created_at.isoformat() if u.created_at else None}
def job_json(j): return {'id':j.id,'title':j.title,'company':j.company,'description':j.description,'required_skills':j.required_skills,'preferred_skills':j.preferred_skills,'location':j.location,'employment_type':j.employment_type,'experience_req':j.experience_req,'education_req':j.education_req,'is_active':j.is_active,'created_at':j.created_at.isoformat() if j.created_at else None}
def _resume_display_name(resume):
    filename = os.path.basename(resume.filename or '')
    # Strip the internal owner/timestamp prefix added by the upload endpoint.
    match = re.match(r'^api_\d+_\d+_(.+)$', filename)
    return match.group(1) if match else (filename or f'Resume-{resume.id}.pdf')

def resume_json(r):
    return {'id':r.id,'filename':_resume_display_name(r),'candidate_name':r.candidate_name,'candidate_email':r.candidate_email,'skills':r.skills,'uploaded_at':r.uploaded_at.isoformat() if r.uploaded_at else None,'file_url':f'/api/v1/resumes/{r.id}/file'}
def analysis_json(a): return {'id':a.id,'resume_id':a.resume_id,'job_id':a.job_id,'final_score':a.final_score,'text_similarity':a.text_similarity,'skill_score':a.skill_score,'keyword_score':a.keyword_score,'content_score':a.content_score,'experience_score':a.experience_score,'education_score':a.education_score,'resume_role':a.resume_role,'job_role':a.job_role,'matching_skills':a.matching_skills,'missing_skills':a.missing_skills,'missing_keywords':a.missing_keywords,'suggestions':a.suggestions,'resources':a.resources,'created_at':a.created_at.isoformat() if a.created_at else None}

def application_json(application, include_candidate=False):
    job = db.session.get(Job, application.job_id)
    resume = db.session.get(Resume, application.resume_id)
    result = {
        'id': application.id,
        'candidate_id': application.candidate_id,
        'job_id': application.job_id,
        'job_title': job.title if job else 'Job unavailable',
        'company': job.company if job else '',
        'location': job.location if job else '',
        'resume_id': application.resume_id,
        'resume_filename': _resume_display_name(resume) if resume else '',
        'status': application.status,
        'applied_at': application.applied_at.isoformat() if application.applied_at else None,
        'updated_at': application.updated_at.isoformat() if application.updated_at else None,
    }
    if include_candidate:
        candidate = db.session.get(User, application.candidate_id)
        result['candidate_name'] = candidate.name if candidate else 'Candidate unavailable'
        result['candidate_email'] = candidate.email if candidate else ''
    return result

@api.get('/health')
def health(): return jsonify(status='ok',service='ResumeAI API',version='1.0.0')

@api.post('/auth/register')
def register():
    d=request.get_json(silent=True) or {}; name=(d.get('name') or '').strip(); email=(d.get('email') or '').strip().lower(); password=d.get('password') or ''; role=d.get('role','candidate')
    if not name or not email or len(password)<8: return jsonify(error='Name, valid email and password (8+ characters) are required.'),400
    if role not in ('candidate','recruiter'): return jsonify(error='Invalid account role.'),400
    if User.query.filter_by(email=email).first(): return jsonify(error='An account with this email already exists.'),409
    u=User(name=name,email=email,role=role); u.set_password(password); db.session.add(u); db.session.commit()
    return jsonify(token=_issue_token(u),user=user_json(u)),201

@api.post('/auth/login')
def login():
    d=request.get_json(silent=True) or {}; email=(d.get('email') or '').strip().lower(); password=d.get('password') or ''; role=d.get('role')
    u=User.query.filter_by(email=email).first()
    if not u or not u.check_password(password): return jsonify(error='Email or password is incorrect.'),401
    if role and u.role != role: return jsonify(error=f'This account is registered as {u.role}.'),403
    return jsonify(token=_issue_token(u),user=user_json(u))

@api.get('/auth/me')
@auth_required
def me(): return jsonify(user=user_json(request.api_user))


@api.get('/profile')
@auth_required
def get_profile():
    """Return the signed-in user's profile and account summary."""
    user = request.api_user
    if user.role == 'candidate':
        stats = {
            'resumes': Resume.query.filter_by(user_id=user.id).count(),
            'analyses': Analysis.query.filter_by(user_id=user.id).count(),
            'applications': Application.query.filter_by(candidate_id=user.id).count(),
        }
    else:
        stats = {
            'jobs': Job.query.filter_by(created_by=user.id).count(),
            'active_jobs': Job.query.filter_by(created_by=user.id, is_active=True).count(),
            'applications': Application.query.join(Job, Application.job_id == Job.id).filter(Job.created_by == user.id).count(),
        }
    return jsonify(user=user_json(user), stats=stats)


@api.patch('/profile')
@auth_required
def update_profile():
    """Update the current user's name/email and optionally change password."""
    data = request.get_json(silent=True) or {}
    user = request.api_user

    name = str(data.get('name', user.name) or '').strip()
    email = str(data.get('email', user.email) or '').strip().lower()
    if not name or len(name) < 2 or len(name) > 100:
        return jsonify(error='Name must contain between 2 and 100 characters.'), 400
    if len(email) > 120 or not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', email):
        return jsonify(error='Enter a valid email address.'), 400

    duplicate = User.query.filter(User.email == email, User.id != user.id).first()
    if duplicate:
        return jsonify(error='This email address is already used by another account.'), 409

    new_password = data.get('new_password') or ''
    current_password = data.get('current_password') or ''
    if new_password:
        if not current_password or not user.check_password(current_password):
            return jsonify(error='Your current password is incorrect.'), 400
        if len(new_password) < 8:
            return jsonify(error='New password must be at least 8 characters.'), 400
        user.set_password(new_password)
    elif current_password:
        return jsonify(error='Enter a new password as well, or clear the current password field.'), 400

    user.name = name
    user.email = email
    db.session.commit()
    return jsonify(message='Profile updated successfully.', user=user_json(user))

@api.get('/dashboard')
@auth_required
def dashboard():
    u=request.api_user
    if u.role=='recruiter':
        jobs=Job.query.filter_by(created_by=u.id).all(); job_ids=[j.id for j in jobs]
        analyses=Analysis.query.filter(Analysis.job_id.in_(job_ids)).all() if job_ids else []
        application_count=Application.query.join(Job, Application.job_id==Job.id).filter(Job.created_by==u.id).count()
        return jsonify(stats={'active_jobs':sum(1 for j in jobs if j.is_active),'total_jobs':len(jobs),'candidates':len({a.candidate_id for a in Application.query.join(Job, Application.job_id==Job.id).filter(Job.created_by==u.id).all()}),'analyses':len(analyses),'applications':application_count},recent_jobs=[job_json(j) for j in sorted(jobs,key=lambda x:x.created_at or datetime.min,reverse=True)[:5]])
    resumes=Resume.query.filter_by(user_id=u.id).order_by(Resume.uploaded_at.desc()).all(); analyses=Analysis.query.filter_by(user_id=u.id).order_by(Analysis.created_at.desc()).all()
    avg=round(sum(a.final_score for a in analyses)/len(analyses),1) if analyses else 0
    return jsonify(stats={'resumes':len(resumes),'analyses':len(analyses),'average_match':avg,'jobs_available':Job.query.filter_by(is_active=True).count(),'applications':Application.query.filter_by(candidate_id=u.id).count()},recent_resumes=[resume_json(r) for r in resumes[:5]],recent_analyses=[analysis_json(a) for a in analyses[:5]])

@api.get('/jobs')
@auth_required
def jobs_list():
    user = request.api_user
    q = Job.query.filter_by(created_by=user.id) if user.role == 'recruiter' else Job.query.filter_by(is_active=True)
    items = q.order_by(Job.created_at.desc()).all()
    term = (request.args.get('q') or '').strip().casefold()
    if term:
        tokens = [token for token in re.findall(r'[a-z0-9+#.]+', term) if token]
        def searchable(job):
            values = [job.title, job.company, job.description, job.location, job.employment_type, job.experience_req, job.education_req]
            values.extend(job.required_skills or [])
            values.extend(job.preferred_skills or [])
            return ' '.join(str(value or '') for value in values).casefold()
        items = [job for job in items if all(token in searchable(job) for token in tokens)]
    applied_ids = set()
    if user.role == 'candidate':
        applied_ids = {row.job_id for row in Application.query.filter_by(candidate_id=user.id).all()}
    return jsonify(jobs=[{**job_json(job), 'has_applied': job.id in applied_ids} for job in items], count=len(items), query=term)

@api.post('/jobs')
@role_required('recruiter')
def create_job():
    d=request.get_json(silent=True) or {}; required=['title','company','description']
    if any(not str(d.get(k,'')).strip() for k in required): return jsonify(error='Title, company and description are required.'),400
    j=Job(created_by=request.api_user.id,title=d['title'].strip(),company=d['company'].strip(),description=d['description'].strip(),location=d.get('location','Remote'),employment_type=d.get('employment_type','Full-time'),experience_req=d.get('experience_req','Not specified'),education_req=d.get('education_req','Not specified'))
    j.required_skills=d.get('required_skills',[]); j.preferred_skills=d.get('preferred_skills',[]); db.session.add(j); db.session.commit()
    return jsonify(job=job_json(j)),201

@api.post('/resumes')
@role_required('candidate')
def upload_resume():
    f=request.files.get('file')
    if not f or not f.filename.lower().endswith('.pdf'): return jsonify(error='Please upload a PDF resume.'),400
    folder=current_app.config.get('UPLOAD_FOLDER') or os.path.join(current_app.root_path,'uploads'); os.makedirs(folder,exist_ok=True)
    filename=secure_filename(f.filename); unique=f"api_{request.api_user.id}_{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}_{filename}"; path=os.path.join(folder,unique); f.save(path)
    try:
        text=extract_text_from_pdf(path)
        if not text.strip(): raise ValueError('No readable text found in this PDF.')
        info=extract_candidate_info(text); sections=extract_sections(text); r=Resume(user_id=request.api_user.id,filename=unique,extracted_text=text,candidate_name=info.get('name','Not detected'),candidate_email=info.get('email','Not detected'),candidate_phone=info.get('phone','Not detected'))
        r.skills=extract_skills(text); r.education=sections.get('education',[]); r.experience=sections.get('experience',[]); r.projects=sections.get('projects',[]); r.certifications=sections.get('certifications',[]); db.session.add(r); db.session.commit()
        return jsonify(resume=resume_json(r)),201
    except Exception as e:
        try: os.remove(path)
        except OSError: pass
        return jsonify(error=str(e)),422

@api.get('/resumes')
@role_required('candidate')
def resumes_list(): return jsonify(resumes=[resume_json(r) for r in Resume.query.filter_by(user_id=request.api_user.id).order_by(Resume.uploaded_at.desc()).all()])

@api.post('/analyses')
@role_required('candidate')
def create_analysis():
    d=request.get_json(silent=True) or {}; r=Resume.query.filter_by(id=d.get('resume_id'),user_id=request.api_user.id).first(); j=Job.query.filter_by(id=d.get('job_id'),is_active=True).first()
    if not r or not j: return jsonify(error='Select one of your resumes and an active job.'),404
    result=run_full_analysis(r.extracted_text,j)
    a=Analysis(resume_id=r.id,job_id=j.id,user_id=request.api_user.id,text_similarity=result['text_similarity'],skill_score=result['skill_score'],keyword_score=result['keyword_score'],content_score=result['content_score'],experience_score=result['experience_score'],education_score=result['education_score'],final_score=result['final_score'],resume_role=result['resume_role'],job_role=result['job_role'],role_confidence=result['role_confidence'])
    a.matching_skills=result['matching_skills']; a.missing_skills=result['missing_skills']; a.missing_keywords=result['missing_keywords']; a.suggestions=result['suggestions']; a.resources=result['resources']; db.session.add(a); db.session.commit()
    return jsonify(analysis=analysis_json(a)),201

@api.get('/resumes/<int:resume_id>/file')
@auth_required
def view_resume_file(resume_id):
    # Candidate owners can view their own files. Recruiters can view a file only
    # when it is associated with an application or analysis for one of their jobs.
    user = request.api_user
    resume = db.session.get(Resume, resume_id)
    if not resume:
        return jsonify(error='Resume not found.'), 404

    permitted = user.role == 'candidate' and resume.user_id == user.id
    if user.role == 'recruiter':
        application_access = (Application.query.join(Job, Application.job_id == Job.id)
                              .filter(Application.resume_id == resume.id, Job.created_by == user.id).first())
        analysis_access = (Analysis.query.join(Job, Analysis.job_id == Job.id)
                           .filter(Analysis.resume_id == resume.id, Job.created_by == user.id).first())
        permitted = bool(application_access or analysis_access)
    if not permitted:
        return jsonify(error='You do not have permission to view this resume.'), 403

    folder = current_app.config.get('UPLOAD_FOLDER') or os.path.join(current_app.root_path, 'uploads')
    stored_name = os.path.basename(resume.filename or '')
    if not stored_name or stored_name != resume.filename:
        return jsonify(error='The stored resume file is unavailable.'), 404
    path = os.path.join(folder, stored_name)
    if not os.path.isfile(path):
        return jsonify(error='The uploaded PDF could not be found on the server.'), 404

    return send_file(path, mimetype='application/pdf', as_attachment=False,
                     download_name=_resume_display_name(resume), conditional=True, max_age=0)


@api.get('/analyses')
@auth_required
def analyses_list():
    q=Analysis.query.filter_by(user_id=request.api_user.id) if request.api_user.role=='candidate' else Analysis.query.join(Job).filter(Job.created_by==request.api_user.id)
    return jsonify(analyses=[analysis_json(a) for a in q.order_by(Analysis.created_at.desc()).limit(100).all()])


@api.get('/applications')
@auth_required
def applications_list():
    user = request.api_user
    if user.role == 'candidate':
        records = Application.query.filter_by(candidate_id=user.id).order_by(Application.applied_at.desc()).all()
        return jsonify(applications=[application_json(row) for row in records])
    records = (Application.query.join(Job, Application.job_id == Job.id)
               .filter(Job.created_by == user.id)
               .order_by(Application.applied_at.desc()).all())
    return jsonify(applications=[application_json(row, include_candidate=True) for row in records])


@api.post('/applications')
@role_required('candidate')
def submit_application():
    data = request.get_json(silent=True) or {}
    try:
        job_id = int(data.get('job_id'))
        resume_id = int(data.get('resume_id'))
    except (TypeError, ValueError):
        return jsonify(error='A valid job_id and resume_id are required.'), 400

    job = Job.query.filter_by(id=job_id, is_active=True).first()
    if not job:
        return jsonify(error='This job is not available for applications.'), 404
    resume = Resume.query.filter_by(id=resume_id, user_id=request.api_user.id).first()
    if not resume:
        return jsonify(error='Choose a resume uploaded to your own account.'), 404

    existing = Application.query.filter_by(candidate_id=request.api_user.id, job_id=job.id).first()
    if existing:
        return jsonify(error='You have already applied to this job.', application=application_json(existing)), 409

    record = Application(candidate_id=request.api_user.id, job_id=job.id, resume_id=resume.id, status='Applied')
    db.session.add(record)
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        existing = Application.query.filter_by(candidate_id=request.api_user.id, job_id=job.id).first()
        if existing:
            return jsonify(error='You have already applied to this job.', application=application_json(existing)), 409
        raise
    return jsonify(message='Application submitted successfully.', application=application_json(record)), 201


@api.patch('/applications/<int:application_id>')
@role_required('recruiter')
def update_application_status(application_id):
    record = (Application.query.join(Job, Application.job_id == Job.id)
              .filter(Application.id == application_id, Job.created_by == request.api_user.id).first())
    if not record:
        return jsonify(error='Application not found for one of your jobs.'), 404
    data = request.get_json(silent=True) or {}
    status = (data.get('status') or '').strip()
    allowed = {'Under Review', 'Shortlisted', 'Rejected', 'Interview', 'Hired'}
    if status not in allowed:
        return jsonify(error='Choose a valid application status.'), 400
    record.status = status
    db.session.commit()
    return jsonify(message='Application status updated.', application=application_json(record, include_candidate=True))
