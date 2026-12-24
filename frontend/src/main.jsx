import React, { useEffect, useMemo, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import {
  LayoutDashboard, BriefcaseBusiness, FileText, ChartNoAxesCombined,
  Users, LogOut, Search, Bell, Plus, ArrowUpRight, Upload,
  ChevronRight, Sparkles, Menu, X, Building2, Clock3, Target,
  ShieldCheck, LoaderCircle, Trash2, RefreshCw, CheckCircle2,
  AlertCircle, BrainCircuit, UserRound, Eye, ExternalLink
} from 'lucide-react';
import './style.css';
import './resumeai-pages.css';

const API_ROOT = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:5000').replace(/\/$/, '');
const API = `${API_ROOT}/api/v1`;
const MAX_RESUME_BYTES = 10 * 1024 * 1024;

async function call(path, { method = 'GET', body, form } = {}) {
  const token = sessionStorage.getItem('resumeai_token');
  const headers = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers['Content-Type'] = 'application/json';

  let response;
  try {
    response = await fetch(`${API}${path}`, {
      method,
      headers,
      body: form || (body !== undefined ? JSON.stringify(body) : undefined)
    });
  } catch {
    throw new Error('Cannot reach the Flask server. Check that python app.py is running on port 5000.');
  }

  const payload = await response.json().catch(() => ({ error: `Server returned an invalid response (${response.status}).` }));
  if (!response.ok) throw new Error(payload.error || `Request failed (${response.status}).`);
  return payload;
}

function displayDate(value) {
  if (!value) return '—';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? '—' : date.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });
}

function score(value) {
  const n = Number(value);
  return Number.isFinite(n) ? `${n.toFixed(1)}%` : '—';
}

function StatCard({ label, value, Icon, note }) {
  return (
    <div className="stat-card">
      <div className="stat-top"><span>{label}</span><div className="stat-icon"><Icon size={18} /></div></div>
      <strong>{value}</strong>
      <small>{note}</small>
    </div>
  );
}

function EmptyState({ title, message, action }) {
  return (
    <div className="empty-state">
      <FileText size={30} />
      <b>{title}</b>
      <p>{message}</p>
      {action || null}
    </div>
  );
}

function Auth({ mode, setMode, onLogin, onRegister, loading, error }) {
  const [role, setRole] = useState('candidate');
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');

  function submit(event) {
    event.preventDefault();
    const payload = { email: email.trim(), password, role };
    if (mode === 'register') onRegister({ ...payload, name: name.trim() });
    else onLogin(payload);
  }

  return (
    <div className="auth-screen">
      <div className="auth-art">
        <div className="auth-brand"><div className="brand-icon"><Sparkles /></div><b>resume<span>ai</span></b></div>
        <div className="art-copy">
          <span className="pill"><Sparkles size={13} /> INTELLIGENT TALENT MATCHING</span>
          <h1>Make talent<br />meet <em>opportunity.</em></h1>
          <p>One workspace for smarter hiring, meaningful insights and better career connections.</p>
          <div className="art-metric"><div><b>AI-powered</b><small>Resume intelligence</small></div><div><b>Skill-first</b><small>Transparent matching</small></div></div>
        </div>
        <div className="art-footer">A smarter way to move forward. <span>✳</span></div>
      </div>
      <div className="auth-form-wrap">
        <form className="auth-form" onSubmit={submit}>
          <div className="eyebrow">WELCOME {mode === 'login' ? 'BACK' : 'ABOARD'}</div>
          <h2>{mode === 'login' ? 'Sign in to your workspace' : 'Create your account'}</h2>
          <p className="muted">{mode === 'login' ? 'Enter your details to continue.' : 'Start building better career connections.'}</p>
          {error && <div className="alert"><AlertCircle size={16} /> {error}</div>}
          <label>Continue as</label>
          <div className="role-switch">
            <button type="button" className={role === 'candidate' ? 'selected' : ''} onClick={() => setRole('candidate')}><Users size={16} /> Candidate</button>
            <button type="button" className={role === 'recruiter' ? 'selected' : ''} onClick={() => setRole('recruiter')}><BriefcaseBusiness size={16} /> Recruiter</button>
          </div>
          {mode === 'register' && <><label htmlFor="register-name">Full name</label><input id="register-name" required minLength="2" value={name} onChange={e => setName(e.target.value)} placeholder="Your name" /></>}
          <label htmlFor="auth-email">Email address</label>
          <input id="auth-email" required type="email" value={email} onChange={e => setEmail(e.target.value)} placeholder="you@example.com" autoComplete="email" />
          <label htmlFor="auth-password">Password</label>
          <input id="auth-password" required minLength="8" type="password" value={password} onChange={e => setPassword(e.target.value)} placeholder="At least 8 characters" autoComplete={mode === 'login' ? 'current-password' : 'new-password'} />
          <button className="primary auth-submit" disabled={loading}>
            {loading ? <LoaderCircle className="spin" size={17} /> : null}
            {mode === 'login' ? 'Sign in' : 'Create account'} <ArrowUpRight size={17} />
          </button>
          <div className="auth-toggle">{mode === 'login' ? 'New to ResumeAI?' : 'Already have an account?'} <button type="button" onClick={() => setMode(mode === 'login' ? 'register' : 'login')}>{mode === 'login' ? 'Create an account' : 'Sign in'}</button></div>
          <small className="auth-note">Secure tab-specific sign-in · Your session stays isolated to this browser tab.</small>
        </form>
      </div>
    </div>
  );
}

function JobForm({ onSave, loading, onCancel }) {
  const [form, setForm] = useState({ title: '', company: '', description: '', location: 'Remote', employment_type: 'Full-time', experience_req: 'Not specified', education_req: 'Not specified', required_skills: '', preferred_skills: '' });
  const [localError, setLocalError] = useState('');
  function change(key, value) { setForm(current => ({ ...current, [key]: value })); }
  function submit(event) {
    event.preventDefault();
    if (!form.title.trim() || !form.company.trim() || !form.description.trim()) {
      setLocalError('Job title, company and job description are required.');
      return;
    }
    setLocalError('');
    onSave({
      ...form,
      required_skills: form.required_skills.split(',').map(x => x.trim()).filter(Boolean),
      preferred_skills: form.preferred_skills.split(',').map(x => x.trim()).filter(Boolean)
    });
  }
  return (
    <section className="panel form-panel">
      <div className="panel-head"><div><h2>Create a job posting</h2><p>Publish a role for candidates to discover and analyse against their resumes.</p></div></div>
      <form className="project-form" onSubmit={submit}>
        {localError && <div className="alert">{localError}</div>}
        <div className="form-grid">
          <div><label>Job title *</label><input value={form.title} onChange={e => change('title', e.target.value)} placeholder="e.g. Data Analyst" required /></div>
          <div><label>Company *</label><input value={form.company} onChange={e => change('company', e.target.value)} placeholder="Company name" required /></div>
          <div><label>Location</label><input value={form.location} onChange={e => change('location', e.target.value)} placeholder="Remote / Noida" /></div>
          <div><label>Employment type</label><select value={form.employment_type} onChange={e => change('employment_type', e.target.value)}><option>Full-time</option><option>Part-time</option><option>Internship</option><option>Contract</option></select></div>
          <div><label>Experience required</label><input value={form.experience_req} onChange={e => change('experience_req', e.target.value)} placeholder="Fresher / 0-1 years" /></div>
          <div><label>Education required</label><input value={form.education_req} onChange={e => change('education_req', e.target.value)} placeholder="MCA / B.Tech / Any graduate" /></div>
          <div className="form-span"><label>Required skills (comma separated)</label><input value={form.required_skills} onChange={e => change('required_skills', e.target.value)} placeholder="Python, SQL, Excel, Power BI" /></div>
          <div className="form-span"><label>Preferred skills (comma separated)</label><input value={form.preferred_skills} onChange={e => change('preferred_skills', e.target.value)} placeholder="Tableau, Git, Statistics" /></div>
          <div className="form-span"><label>Job description *</label><textarea rows="6" value={form.description} onChange={e => change('description', e.target.value)} placeholder="Describe the responsibilities and requirements..." required /></div>
        </div>
        <div className="form-actions"><button type="button" className="subtle-btn" onClick={onCancel}>Cancel</button><button className="primary" disabled={loading}>{loading ? <LoaderCircle className="spin" size={16} /> : <Plus size={16} />} Publish job</button></div>
      </form>
    </section>
  );
}

function AnalysisResult({ analysis }) {
  if (!analysis) return null;
  const groups = [
    ['Text similarity', analysis.text_similarity], ['Skills match', analysis.skill_score],
    ['Keyword match', analysis.keyword_score], ['Resume content', analysis.content_score],
    ['Experience', analysis.experience_score], ['Education', analysis.education_score]
  ];
  return (
    <section className="panel result-panel">
      <div className="panel-head"><div><h2><BrainCircuit size={18} /> Resume match result</h2><p>AI-assisted comparison for the selected job. Review the evidence before making decisions.</p></div><span className="score-pill">{score(analysis.final_score)} match</span></div>
      <div className="score-grid">{groups.map(([label, value]) => <div className="score-item" key={label}><span>{label}</span><b>{score(value)}</b></div>)}</div>
      <div className="result-columns">
        <div><h3>Matching skills</h3><div className="tag-list">{(analysis.matching_skills || []).length ? analysis.matching_skills.map((x, i) => <span className="tag good" key={`${x}-${i}`}>{x}</span>) : <small>None identified</small>}</div></div>
        <div><h3>Skills to improve</h3><div className="tag-list">{(analysis.missing_skills || []).length ? analysis.missing_skills.map((x, i) => <span className="tag missing" key={`${x}-${i}`}>{x}</span>) : <small>No missing skills returned</small>}</div></div>
        <div><h3>Missing keywords</h3><div className="tag-list">{(analysis.missing_keywords || []).length ? analysis.missing_keywords.map((x, i) => <span className="tag" key={`${x}-${i}`}>{x}</span>) : <small>No missing keywords returned</small>}</div></div>
      </div>
      <div className="result-columns">
        <div><h3>Suggestions</h3>{(analysis.suggestions || []).length ? <ul>{analysis.suggestions.map((x, i) => <li key={i}>{x}</li>)}</ul> : <small>No suggestions returned.</small>}</div>
        <div><h3>Learning resources</h3>{(analysis.resources || []).length ? <ul>{analysis.resources.map((x, i) => <li key={i}>{typeof x === 'string' ? x : (x.title || x.name || JSON.stringify(x))}</li>)}</ul> : <small>No resources returned.</small>}</div>
      </div>
    </section>
  );
}


function ProfileForm({ user, stats = {}, onSave, loading }) {
  const [name, setName] = useState(user?.name || '');
  const [email, setEmail] = useState(user?.email || '');
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [formError, setFormError] = useState('');

  useEffect(() => {
    setName(user?.name || '');
    setEmail(user?.email || '');
  }, [user?.id, user?.name, user?.email]);

  async function submit(event) {
    event.preventDefault();
    setFormError('');
    if (name.trim().length < 2) { setFormError('Please enter your full name.'); return; }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) { setFormError('Please enter a valid email address.'); return; }
    if (newPassword && (!currentPassword || newPassword.length < 8)) {
      setFormError('Enter your current password and a new password of at least 8 characters.');
      return;
    }
    const payload = { name: name.trim(), email: email.trim() };
    if (newPassword) {
      payload.current_password = currentPassword;
      payload.new_password = newPassword;
    }
    const saved = await onSave(payload);
    if (saved) { setCurrentPassword(''); setNewPassword(''); }
  }

  const memberDate = user?.created_at ? new Date(user.created_at).toLocaleDateString('en-IN', { day: 'numeric', month: 'long', year: 'numeric' }) : 'Not available';
  const isRecruiter = user?.role === 'recruiter';

  return (
    <div className="profile-page">
      <section className="panel profile-hero">
        <div className="profile-avatar-large">{(user?.name || 'U').trim().charAt(0).toUpperCase()}</div>
        <div className="profile-hero-copy">
          <span className="eyebrow">ACCOUNT PROFILE</span>
          <h2>{user?.name || 'User'}</h2>
          <p>{user?.email || ''}</p>
          <span className="profile-role"><UserRound size={14} /> {isRecruiter ? 'Recruiter account' : 'Candidate account'}</span>
        </div>
      </section>

      <section className="panel profile-panel">
        <div className="panel-head"><div><h2>Personal information</h2><p>Update the name and email address associated with your ResumeAI account.</p></div></div>
        <form className="project-form" onSubmit={submit}>
          {formError && <div className="alert"><AlertCircle size={15} /> {formError}</div>}
          <div className="form-grid">
            <div><label htmlFor="profile-name">Full name</label><input id="profile-name" autoComplete="name" value={name} onChange={e => setName(e.target.value)} required minLength="2" maxLength="100" /></div>
            <div><label htmlFor="profile-email">Email address</label><input id="profile-email" type="email" autoComplete="email" value={email} onChange={e => setEmail(e.target.value)} required maxLength="120" /></div>
          </div>
          <div className="profile-password-block">
            <h3>Change password <span>(optional)</span></h3>
            <p>Leave both password fields blank if you do not want to change your password.</p>
            <div className="form-grid">
              <div><label htmlFor="profile-current-password">Current password</label><input id="profile-current-password" type="password" autoComplete="current-password" value={currentPassword} onChange={e => setCurrentPassword(e.target.value)} /></div>
              <div><label htmlFor="profile-new-password">New password</label><input id="profile-new-password" type="password" autoComplete="new-password" minLength="8" value={newPassword} onChange={e => setNewPassword(e.target.value)} placeholder="At least 8 characters" /></div>
            </div>
          </div>
          <div className="form-actions"><button className="primary" disabled={loading}>{loading ? <LoaderCircle className="spin" size={16} /> : <CheckCircle2 size={16} />} Save profile</button></div>
        </form>
      </section>

      <section className="profile-facts-grid">
        <div className="profile-fact"><span>Account ID</span><b>#{user?.id ?? '—'}</b></div>
        <div className="profile-fact"><span>Account type</span><b>{isRecruiter ? 'Recruiter' : 'Candidate'}</b></div>
        <div className="profile-fact"><span>Member since</span><b>{memberDate}</b></div>
        {isRecruiter ? <>
          <div className="profile-fact"><span>Job postings</span><b>{stats.jobs ?? 0}</b></div>
          <div className="profile-fact"><span>Active jobs</span><b>{stats.active_jobs ?? 0}</b></div>
          <div className="profile-fact"><span>Applications received</span><b>{stats.applications ?? 0}</b></div>
        </> : <>
          <div className="profile-fact"><span>Uploaded resumes</span><b>{stats.resumes ?? 0}</b></div>
          <div className="profile-fact"><span>Saved analyses</span><b>{stats.analyses ?? 0}</b></div>
          <div className="profile-fact"><span>Applications</span><b>{stats.applications ?? 0}</b></div>
        </>}
      </section>
    </div>
  );
}

function ResumePdfPreview({ resumeId, filename = 'Resume.pdf', onClose }) {
  const [pdfUrl, setPdfUrl] = useState('');
  const [pdfError, setPdfError] = useState('');
  const [pdfLoading, setPdfLoading] = useState(true);

  useEffect(() => {
    let active = true;
    let objectUrl = '';
    const token = sessionStorage.getItem('resumeai_token');
    setPdfUrl('');
    setPdfError('');
    setPdfLoading(true);

    fetch(`${API}/resumes/${resumeId}/file`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {}
    })
      .then(async response => {
        if (!response.ok) {
          const payload = await response.json().catch(() => ({}));
          throw new Error(payload.error || `Unable to open resume (${response.status}).`);
        }
        return response.blob();
      })
      .then(blob => {
        if (!active) return;
        objectUrl = URL.createObjectURL(blob);
        setPdfUrl(objectUrl);
      })
      .catch(error => { if (active) setPdfError(error.message); })
      .finally(() => { if (active) setPdfLoading(false); });

    return () => {
      active = false;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [resumeId]);

  return (
    <section className="panel pdf-preview-panel">
      <div className="panel-head">
        <div><h2>Resume preview</h2><p>{filename}</p></div>
        <div className="pdf-preview-actions">
          {pdfUrl && <a className="subtle-btn" href={pdfUrl} target="_blank" rel="noreferrer"><ExternalLink size={14} /> Open PDF</a>}
          {pdfUrl && <a className="subtle-btn" href={pdfUrl} download={filename}><FileText size={14} /> Download</a>}
          {onClose && <button className="subtle-btn" onClick={onClose}>Close</button>}
        </div>
      </div>
      {pdfLoading && <div className="pdf-preview-message">Loading your PDF…</div>}
      {pdfError && <div className="alert"><AlertCircle size={16} /> {pdfError}</div>}
      {pdfUrl && <iframe className="resume-pdf-frame" src={pdfUrl} title={`PDF preview: ${filename}`} />}
    </section>
  );
}

function App() {
  const [user, setUser] = useState(null);
  const [page, setPage] = useState('Overview');
  const [dashboard, setDashboard] = useState(null);
  const [jobs, setJobs] = useState([]);
  const [resumes, setResumes] = useState([]);
  const [analyses, setAnalyses] = useState([]);
  const [applications, setApplications] = useState([]);
  const [profileDetails, setProfileDetails] = useState(null);
  const [previewResumeId, setPreviewResumeId] = useState('');
  const [latestAnalysis, setLatestAnalysis] = useState(null);
  const [selectedResumeId, setSelectedResumeId] = useState('');
  const [selectedJobId, setSelectedJobId] = useState('');
  const [loading, setLoading] = useState(false);
  const [actionLoading, setActionLoading] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [query, setQuery] = useState('');
  const [jobSearch, setJobSearch] = useState('');
  const [mobile, setMobile] = useState(false);
  const [showAuth, setShowAuth] = useState(!sessionStorage.getItem('resumeai_token'));
  const [authMode, setAuthMode] = useState('login');
  const fileInputRef = useRef(null);

  async function refresh(activeUser = user) {
    if (!activeUser) return;
    setLoading(true);
    setError('');
    try {
      const jobsPath = `/jobs${jobSearch.trim() ? `?q=${encodeURIComponent(jobSearch.trim())}` : ''}`;
      const requests = [call('/dashboard'), call(jobsPath), call('/analyses'), call('/applications')];
      if (activeUser.role === 'candidate') requests.push(call('/resumes'));
      const results = await Promise.all(requests);
      setDashboard(results[0]);
      setJobs(results[1].jobs || []);
      setAnalyses(results[2].analyses || []);
      setApplications(results[3].applications || []);
      if (activeUser.role === 'candidate') {
        const list = results[4].resumes || [];
        setResumes(list);
        setSelectedResumeId(current => current || (list[0]?.id ? String(list[0].id) : ''));
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    const token = sessionStorage.getItem('resumeai_token');
    if (!token) return;
    call('/auth/me')
      .then(result => { setUser(result.user); setShowAuth(false); })
      .catch(() => { sessionStorage.removeItem('resumeai_token'); setShowAuth(true); });
  }, []);

  useEffect(() => {
    if (user) refresh(user);
  }, [user, page, jobSearch]);

  useEffect(() => {
    if (!user || page !== 'User Profile') return;
    let active = true;
    call('/profile')
      .then(result => { if (active) setProfileDetails(result); })
      .catch(err => { if (active) setError(err.message); });
    return () => { active = false; };
  }, [user, page]);

  async function login(payload) {
    setActionLoading(true); setError('');
    try {
      const result = await call('/auth/login', { method: 'POST', body: payload });
      sessionStorage.setItem('resumeai_token', result.token);
      setUser(result.user); setShowAuth(false); setPage('Overview'); setNotice('Signed in successfully.');
    } catch (err) { setError(err.message); }
    finally { setActionLoading(false); }
  }

  async function register(payload) {
    setActionLoading(true); setError('');
    try {
      const result = await call('/auth/register', { method: 'POST', body: payload });
      sessionStorage.setItem('resumeai_token', result.token);
      setUser(result.user); setShowAuth(false); setPage('Overview'); setNotice('Account created successfully.');
    } catch (err) { setError(err.message); }
    finally { setActionLoading(false); }
  }

  async function updateProfile(payload) {
    setActionLoading(true); setError(''); setNotice('');
    try {
      const result = await call('/profile', { method: 'PATCH', body: payload });
      setUser(result.user);
      setProfileDetails(current => current ? { ...current, user: result.user } : current);
      setNotice(result.message || 'Profile updated successfully.');
      return true;
    } catch (err) {
      setError(err.message);
      return false;
    } finally {
      setActionLoading(false);
    }
  }

  function logout() {
    sessionStorage.removeItem('resumeai_token');
    setUser(null); setDashboard(null); setJobs([]); setResumes([]); setAnalyses([]); setApplications([]);
    setLatestAnalysis(null); setProfileDetails(null); setPreviewResumeId(''); setShowAuth(true); setAuthMode('login'); setPage('Overview');
  }

  async function uploadResume(event) {
    const input = event.currentTarget;
    const file = input.files?.[0];
    if (!file) return;
    if (!file.name.toLowerCase().endsWith('.pdf') || (file.type && file.type !== 'application/pdf')) {
      setError('Please choose a PDF resume file.'); input.value = ''; return;
    }
    if (file.size > MAX_RESUME_BYTES) {
      setError('The PDF is larger than 10 MB. Please choose a smaller file.'); input.value = ''; return;
    }
    const form = new FormData();
    form.append('file', file);
    setActionLoading(true); setError(''); setNotice('');
    try {
      const result = await call('/resumes', { method: 'POST', form });
      if (result.resume?.id) setSelectedResumeId(String(result.resume.id));
      await refresh(user);
      setPage('My Resumes');
      setNotice(`Resume “${file.name}” uploaded and processed successfully.`);
    } catch (err) { setError(err.message); }
    finally { setActionLoading(false); input.value = ''; }
  }

  async function runAnalysis() {
    if (!selectedResumeId || !selectedJobId) { setError('Select both a resume and a job before starting analysis.'); return; }
    setActionLoading(true); setError(''); setNotice('');
    try {
      const result = await call('/analyses', { method: 'POST', body: { resume_id: Number(selectedResumeId), job_id: Number(selectedJobId) } });
      setLatestAnalysis(result.analysis);
      setPreviewResumeId(String(result.analysis.resume_id));
      await refresh(user);
      setNotice('Resume analysis completed and saved.');
    } catch (err) { setError(err.message); }
    finally { setActionLoading(false); }
  }

  async function createJob(payload) {
    setActionLoading(true); setError(''); setNotice('');
    try {
      await call('/jobs', { method: 'POST', body: payload });
      await refresh(user);
      setPage('My Jobs');
      setNotice('Job posting created successfully.');
    } catch (err) { setError(err.message); }
    finally { setActionLoading(false); }
  }

  async function applyToJob(jobId) {
    const chosenResume = selectedResumeId || (resumes[0]?.id ? String(resumes[0].id) : '');
    if (!chosenResume) {
      setNotice('Upload a PDF resume before applying.');
      setPage('My Resumes');
      return;
    }
    const existing = applications.find(item => Number(item.job_id) === Number(jobId));
    if (existing) {
      setNotice(`You have already applied. Current status: ${existing.status}.`);
      return;
    }
    setActionLoading(true); setError(''); setNotice('');
    try {
      const result = await call('/applications', {
        method: 'POST',
        body: { job_id: Number(jobId), resume_id: Number(chosenResume) }
      });
      await refresh(user);
      setPage('My Applications');
      setNotice(result.message || 'Your application was submitted successfully.');
    } catch (err) { setError(err.message); }
    finally { setActionLoading(false); }
  }

  async function updateApplicationStatus(applicationId, status) {
    setActionLoading(true); setError(''); setNotice('');
    try {
      const result = await call(`/applications/${applicationId}`, { method: 'PATCH', body: { status } });
      await refresh(user);
      setNotice(result.message || 'Application status updated.');
    } catch (err) { setError(err.message); }
    finally { setActionLoading(false); }
  }

  function submitJobSearch(event) {
    event.preventDefault();
    setJobSearch(query.trim());
    setPage(isRecruiter ? 'My Jobs' : 'Find Jobs');
  }

  function clearJobSearch() {
    setQuery('');
    setJobSearch('');
  }

  const isRecruiter = user?.role === 'recruiter';
  const nav = isRecruiter
    ? [['Overview', LayoutDashboard], ['My Jobs', BriefcaseBusiness], ['Create Job', Plus], ['Applications', FileText], ['Candidates', Users], ['Analytics', ChartNoAxesCombined]]
    : [['Overview', LayoutDashboard], ['Find Jobs', BriefcaseBusiness], ['My Resumes', FileText], ['My Matches', Target], ['My Applications', Clock3], ['Analysis History', ChartNoAxesCombined]];
  const filteredJobs = useMemo(() => { const tokens = query.trim().toLowerCase().split(/\s+/).filter(Boolean); return jobs.filter(job => { const searchable = `${job.title} ${job.company} ${job.location} ${job.description} ${job.employment_type} ${job.experience_req} ${(job.required_skills || []).join(' ')} ${(job.preferred_skills || []).join(' ')}`.toLowerCase(); return tokens.every(token => searchable.includes(token)); }); }, [jobs, query]);
  const title = page;
  const stats = dashboard?.stats || {};

  function selectJobForMatch(jobId) {
    setSelectedJobId(String(jobId));
    setPage('My Matches');
  }

  function renderJobs({ recruiter = false } = {}) {
    return (
      <section className="panel table-panel">
        <div className="panel-head">
          <div><h2>{recruiter ? 'Your job postings' : 'Available opportunities'}</h2><p>{recruiter ? 'Jobs created by your recruiter account.' : 'Search active jobs and apply using one of your saved resumes.'}</p></div>
          {recruiter && <button className="primary" onClick={() => setPage('Create Job')}><Plus size={16} /> Post a job</button>}
        </div>
        {!recruiter && <div className="job-resume-toolbar">
          <div><label htmlFor="application-resume">Resume to attach to applications</label>
            <select id="application-resume" value={selectedResumeId} onChange={e => setSelectedResumeId(e.target.value)}>
              <option value="">Choose a resume</option>
              {resumes.map(resume => <option key={resume.id} value={resume.id}>{resume.filename}</option>)}
            </select>
          </div>
          {!resumes.length && <button className="subtle-btn" onClick={() => setPage('My Resumes')}>Upload resume to apply</button>}
        </div>}
        <div className="job-results-meta">
          <span>{filteredJobs.length} {filteredJobs.length === 1 ? 'job' : 'jobs'} shown</span>
          {jobSearch && <button type="button" className="text-link clear-search" onClick={clearJobSearch}>Clear search</button>}
        </div>
        <div className="job-list">
          {filteredJobs.map(job => {
            const application = applications.find(item => Number(item.job_id) === Number(job.id));
            return <div className="job-row job-row-expanded" key={job.id}>
              <div className="company-logo">{job.company?.[0] || 'C'}</div>
              <div className="job-main">
                <b>{job.title}</b>
                <span>{job.company} · {job.location || 'Location not specified'}</span>
                <small>{job.experience_req || 'Experience not specified'} · {job.education_req || 'Education not specified'}</small>
                {!!(job.required_skills || []).length && <small>Skills: {job.required_skills.join(', ')}</small>}
              </div>
              <span className="job-type">{job.employment_type || 'Full-time'}</span>
              <span className="job-status"><i /> {job.is_active === false ? 'Inactive' : 'Active'}</span>
              {!recruiter && <div className="job-actions">
                <button className="apply-button" disabled={actionLoading || Boolean(application)} onClick={() => applyToJob(job.id)}>
                  {application ? `Applied · ${application.status}` : (actionLoading ? 'Please wait…' : 'Apply Now')}
                </button>
                <button className="subtle-btn" onClick={() => selectJobForMatch(job.id)}>Analyse match <ArrowUpRight size={15} /></button>
              </div>}
            </div>;
          })}
          {!filteredJobs.length && <EmptyState title="No jobs found" message={query || jobSearch ? 'No active jobs match this search. Try another title, company, location or skill.' : 'There are currently no active jobs in the database.'} />}
        </div>
      </section>
    );
  }

  function renderOverview() {
    return <>
      <div className="stats-grid">
        {isRecruiter ? <>
          <StatCard label="Active jobs" value={stats.active_jobs ?? 0} Icon={BriefcaseBusiness} note="Open opportunities" />
          <StatCard label="Candidates" value={stats.candidates ?? 0} Icon={Users} note="With analyses for your jobs" />
          <StatCard label="Total analyses" value={stats.analyses ?? 0} Icon={ChartNoAxesCombined} note="Resume evaluations" />
          <StatCard label="Total postings" value={stats.total_jobs ?? 0} Icon={Building2} note="Created by you" />
        </> : <>
          <StatCard label="My resumes" value={stats.resumes ?? resumes.length} Icon={FileText} note="Documents uploaded" />
          <StatCard label="Analyses run" value={stats.analyses ?? analyses.length} Icon={ChartNoAxesCombined} note="Completed matches" />
          <StatCard label="Average match" value={score(stats.average_match ?? 0)} Icon={Target} note="Across saved analyses" />
          <StatCard label="Open opportunities" value={stats.jobs_available ?? jobs.length} Icon={BriefcaseBusiness} note="Active job postings" />
        </>}
      </div>
      <div className="dashboard-grid">
        <section className="panel chart-panel">
          <div className="panel-head"><div><h2>Workspace snapshot</h2><p>{isRecruiter ? 'Current hiring activity from your account.' : 'Your current resume and matching activity.'}</p></div><button className="subtle-btn" onClick={() => refresh(user)}><RefreshCw size={15} /> Refresh</button></div>
          <div className="snapshot-grid">
            <div><b>{isRecruiter ? (stats.active_jobs ?? 0) : (stats.resumes ?? 0)}</b><span>{isRecruiter ? 'Active job posts' : 'Uploaded resumes'}</span></div>
            <div><b>{isRecruiter ? (stats.analyses ?? 0) : (stats.analyses ?? 0)}</b><span>Saved analyses</span></div>
            <div><b>{jobs.length}</b><span>{isRecruiter ? 'Your job records' : 'Available jobs'}</span></div>
          </div>
          <div className="chart-foot"><span><i className="legend-dot" /> Live database summary</span><small>Historical chart data is not yet exposed by the current API.</small></div>
        </section>
        <section className="panel insight-panel"><div className="panel-head"><div><h2><Sparkles size={17} /> AI insights</h2><p>Guidance for responsible screening</p></div></div>
          <div className="insight"><div className="insight-icon"><Target size={19} /></div><div><b>{isRecruiter ? 'Improve candidate discovery' : 'Improve your match score'}</b><p>{isRecruiter ? 'Add clear required skills and experience criteria to each job.' : 'Compare your resume with a job description and review the missing skills.'}</p></div></div>
          <div className="insight"><div className="insight-icon peach"><ShieldCheck size={19} /></div><div><b>Responsible AI screening</b><p>Scores are decision-support signals, not a substitute for human review.</p></div></div>
          <button className="text-link" onClick={() => setPage(isRecruiter ? 'My Jobs' : 'Find Jobs')}>Explore workspace <ArrowUpRight size={15} /></button>
        </section>
      </div>
      {renderJobs({ recruiter: isRecruiter })}
    </>;
  }

  function renderResumes() {
    return <>
      <section className="panel table-panel"><div className="panel-head"><div><h2>My resumes</h2><p>PDF resumes uploaded to your candidate account.</p></div><button className="primary" onClick={() => fileInputRef.current?.click()} disabled={actionLoading}><Upload size={16} /> Upload PDF</button></div>
        <div className="resume-list">
          {resumes.map(resume => <div className="resume-row" key={resume.id}>
            <div className="company-logo"><FileText size={18} /></div>
            <div className="job-main"><b>{resume.filename}</b><span>{resume.candidate_name || 'Candidate'} · {resume.candidate_email || 'Email not detected'}</span><small>Uploaded {displayDate(resume.uploaded_at)} · Resume ID #{resume.id}</small></div>
            <div className="resume-row-actions">
              <button className="subtle-btn" onClick={() => setPreviewResumeId(String(resume.id))}><Eye size={14} /> Preview PDF</button>
              <button className={`subtle-btn ${String(selectedResumeId) === String(resume.id) ? 'selected-resume' : ''}`} onClick={() => { setSelectedResumeId(String(resume.id)); setPage('My Matches'); }}>{String(selectedResumeId) === String(resume.id) ? 'Selected' : 'Use for matching'}</button>
            </div>
          </div>)}
          {!resumes.length && <EmptyState title="No resumes uploaded" message="Upload a PDF resume. The backend will extract its text and detected skills." action={<button className="primary" onClick={() => fileInputRef.current?.click()}><Upload size={16} /> Choose PDF</button>} />}
        </div>
      </section>
      {previewResumeId && (() => { const file = resumes.find(item => String(item.id) === String(previewResumeId)); return file ? <ResumePdfPreview resumeId={file.id} filename={file.filename} onClose={() => setPreviewResumeId('')} /> : null; })()}
    </>;
  }

  function renderMatches() {
    return <>
      <section className="panel form-panel"><div className="panel-head"><div><h2>Analyse resume against a job</h2><p>Select one of your uploaded resumes and an active job. The Flask NLP engine will calculate the match.</p></div><BrainCircuit size={23} /></div>
        <div className="form-grid">
          <div><label htmlFor="match-resume">Select resume</label><select id="match-resume" value={selectedResumeId} onChange={e => setSelectedResumeId(e.target.value)}><option value="">Choose a resume</option>{resumes.map(r => <option key={r.id} value={r.id}>{r.filename}</option>)}</select></div>
          <div><label htmlFor="match-job">Select job</label><select id="match-job" value={selectedJobId} onChange={e => setSelectedJobId(e.target.value)}><option value="">Choose a job</option>{jobs.map(j => <option key={j.id} value={j.id}>{j.title} — {j.company}</option>)}</select></div>
        </div>
        <div className="form-actions">
          <button className="subtle-btn" onClick={() => selectedResumeId && setPreviewResumeId(String(selectedResumeId))} disabled={!selectedResumeId}><Eye size={15} /> Preview selected PDF</button>
          <button className="primary" onClick={runAnalysis} disabled={actionLoading || !resumes.length || !jobs.length}><Sparkles size={16} /> {actionLoading ? 'Analysing...' : 'Run AI analysis'}</button>
        </div>
        {!resumes.length && <p className="inline-note">Upload a resume first from the My Resumes page.</p>}
        {!jobs.length && <p className="inline-note">No active jobs are available to compare against.</p>}
      </section>
      {previewResumeId && (() => { const file = resumes.find(item => String(item.id) === String(previewResumeId)); return file ? <ResumePdfPreview resumeId={file.id} filename={file.filename} onClose={() => setPreviewResumeId('')} /> : null; })()}
      <AnalysisResult analysis={latestAnalysis} />
      <section className="panel table-panel"><div className="panel-head"><div><h2>Previous analyses</h2><p>Analysis records stored in the database.</p></div></div>
        <div className="analysis-list">{analyses.map(item => <div className="analysis-row" key={item.id}><div><b>Analysis #{item.id}</b><span>Resume #{item.resume_id} · Job #{item.job_id}</span><small>{displayDate(item.created_at)}</small></div><strong>{score(item.final_score)}</strong></div>)}{!analyses.length && <EmptyState title="No analyses yet" message="Your completed resume-to-job comparisons will appear here." />}</div>
      </section>
    </>;
  }

  function renderHistory() {
    return <section className="panel table-panel"><div className="panel-head"><div><h2>Analysis history</h2><p>Your saved resume matching results.</p></div><button className="subtle-btn" onClick={() => setPage('My Matches')}>New analysis <ArrowUpRight size={15} /></button></div>
      <div className="analysis-list">{analyses.map(item => <div className="analysis-row" key={item.id}><div><b>Analysis #{item.id}</b><span>Resume #{item.resume_id} · Job #{item.job_id}</span><small>{displayDate(item.created_at)}</small></div><strong>{score(item.final_score)}</strong></div>)}{!analyses.length && <EmptyState title="No analysis history" message="Run an AI match to save your first result." />}</div>
    </section>;
  }

  function renderRecruiterCandidates() {
    return <section className="panel table-panel"><div className="panel-head"><div><h2>Candidate analysis activity</h2><p>Analyses submitted for jobs owned by your recruiter account.</p></div></div>
      <div className="analysis-list">{analyses.map(item => <div className="analysis-row" key={item.id}><div><b>Resume #{item.resume_id} · Job #{item.job_id}</b><span>{item.resume_role || 'Role not detected'} → {item.job_role || 'Job role not detected'}</span><small>Analysis #{item.id} · {displayDate(item.created_at)}</small></div><div className="analysis-row-actions"><strong>{score(item.final_score)}</strong><button className="subtle-btn" onClick={() => setPreviewResumeId(String(item.resume_id))}><Eye size={14} /> View resume</button></div></div>)}{!analyses.length && <EmptyState title="No candidate analyses yet" message="When candidates analyse their resumes against your jobs, the records will appear here." />}</div>
      {previewResumeId && <ResumePdfPreview resumeId={previewResumeId} filename={`Resume-${previewResumeId}.pdf`} onClose={() => setPreviewResumeId('')} />}
    </section>;
  }

  function renderApplications() {
    const statusOptions = ['Under Review', 'Shortlisted', 'Rejected', 'Interview', 'Hired'];
    return <section className="panel table-panel">
      <div className="panel-head"><div><h2>{isRecruiter ? 'Received applications' : 'My applications'}</h2><p>{isRecruiter ? 'Review candidates who applied to jobs posted by your account.' : 'Track the status of jobs you have applied for.'}</p></div><span className="application-count">{applications.length} total</span></div>
      <div className="application-list">
        {applications.map(item => <article className="application-card" key={item.id}>
          <div className="application-main">
            <div className="application-title"><b>{item.job_title}</b><span>{item.company}{item.location ? ` · ${item.location}` : ''}</span></div>
            {isRecruiter ? <div className="application-candidate"><b>{item.candidate_name || 'Candidate'}</b><span>{item.candidate_email || 'Email unavailable'}</span><small>Resume: {item.resume_filename || `#${item.resume_id}`}</small></div> : <div className="application-candidate"><span>Submitted resume: {item.resume_filename || `#${item.resume_id}`}</span></div>}
            <small>Applied {displayDate(item.applied_at)} · Application #{item.id}</small>
          </div>
          <button className="subtle-btn" onClick={() => setPreviewResumeId(String(item.resume_id))}><Eye size={14} /> View resume</button>
          {isRecruiter ? <label className="application-status-control">Update status
            <select value={item.status} disabled={actionLoading} onChange={e => updateApplicationStatus(item.id, e.target.value)}>
              <option value="Applied">Applied</option>
              {statusOptions.map(status => <option key={status} value={status}>{status}</option>)}
            </select>
          </label> : <span className={`application-status status-${String(item.status).toLowerCase().replaceAll(' ', '-')}`}>{item.status}</span>}
        </article>)}
        {!applications.length && <EmptyState title="No applications yet" message={isRecruiter ? 'Applications from candidates for your jobs will appear here.' : 'When you apply to an active job, it will appear here with its current status.'} action={!isRecruiter ? <button className="primary" onClick={() => setPage('Find Jobs')}>Browse jobs</button> : null} />}
      </div>
      {previewResumeId && <ResumePdfPreview resumeId={previewResumeId} filename={`Resume-${previewResumeId}.pdf`} onClose={() => setPreviewResumeId('')} />}
    </section>;
  }

  function renderAnalytics() {
    return <>
      <div className="stats-grid">
        <StatCard label="Active jobs" value={stats.active_jobs ?? 0} Icon={BriefcaseBusiness} note="Currently active" />
        <StatCard label="Candidates" value={stats.candidates ?? 0} Icon={Users} note="Candidates with analyses" />
        <StatCard label="Analyses" value={stats.analyses ?? analyses.length} Icon={ChartNoAxesCombined} note="Stored evaluations" />
        <StatCard label="Job postings" value={stats.total_jobs ?? jobs.length} Icon={Building2} note="Owned by your account" />
      </div>
      {renderRecruiterCandidates()}
    </>;
  }

  function renderContent() {
    if (!user) return null;
    if (page === 'Overview' || page === 'User Workspace') return renderOverview();
    if (page === 'User Profile') return <ProfileForm user={profileDetails?.user || user} stats={profileDetails?.stats || stats} onSave={updateProfile} loading={actionLoading} />;
    if (!isRecruiter && page === 'Find Jobs') return renderJobs();
    if (!isRecruiter && page === 'My Resumes') return renderResumes();
    if (!isRecruiter && page === 'My Matches') return renderMatches();
    if (!isRecruiter && page === 'Analysis History') return renderHistory();
    if (!isRecruiter && page === 'My Applications') return renderApplications();
    if (isRecruiter && page === 'My Jobs') return renderJobs({ recruiter: true });
    if (isRecruiter && page === 'Applications') return renderApplications();
    if (isRecruiter && page === 'Create Job') return <JobForm onSave={createJob} loading={actionLoading} onCancel={() => setPage('My Jobs')} />;
    if (isRecruiter && page === 'Candidates') return renderRecruiterCandidates();
    if (isRecruiter && page === 'Analytics') return renderAnalytics();
    return <EmptyState title="Page not available" message="This page is not part of the current API-connected build." />;
  }

  return (
    <div className="app-shell">
      <aside className={`sidebar ${mobile ? 'open' : ''}`}>
        <div className="brand"><div className="brand-icon"><Sparkles size={21} /></div><div><b>resume<span>ai</span></b><small>TALENT INTELLIGENCE</small></div><button className="mobile-close" onClick={() => setMobile(false)}><X /></button></div>
        <button type="button" className="workspace workspace-button" title="User Workspace" aria-label="Open User Workspace" onClick={() => { setPage('User Workspace'); setMobile(false); setError(''); setNotice(''); }}><span className="avatar">{user?.name?.[0] || 'R'}</span><span className="workspace-user-copy"><b>{user?.name || 'Welcome'}</b><small>{isRecruiter ? 'Recruiter workspace' : 'Candidate workspace'}</small></span><ChevronRight size={15} /></button>
        <div className="nav-label">WORKSPACE</div>
        <nav>{nav.map(([name, Icon]) => <button key={name} className={page === name || (name === 'Overview' && page === 'User Workspace') ? 'active' : ''} onClick={() => { setPage(name); setMobile(false); setError(''); }}><Icon size={18} />{name}</button>)}</nav>
        <div className="sidebar-bottom"><div className="plan-card"><div className="plan-top"><ShieldCheck size={16} /> PROJECT DEMO</div><b>Smart hiring,</b><b>better matching.</b><p>AI-assisted insights to support better career decisions.</p></div><button type="button" className="logout profile-sidebar-button" onClick={() => { setPage('User Profile'); setMobile(false); setError(''); setNotice(''); }}><UserRound size={17} /> User Profile</button><button className="logout" onClick={logout}><LogOut size={17} /> Sign out</button><small className="version">RESUMEAI · MCA MAJOR PROJECT</small></div>
      </aside>
      <main className="main">
        <header className="topbar"><button className="mobile-menu" onClick={() => setMobile(true)}><Menu /></button><div className="crumb">Workspace <ChevronRight size={14} /> <b>{title}</b></div><div className="top-actions"><form className="searchbox" role="search" onSubmit={submitJobSearch}><Search size={16} /><input aria-label="Search jobs" placeholder="Search title, company, location, skills…" value={query} onChange={e => setQuery(e.target.value)} /><button type="submit" title="Search jobs"><ArrowUpRight size={15} /></button></form><button className="icon-btn" title="Notifications"><Bell size={18} /></button><button type="button" className="top-avatar profile-avatar-button" title="User Profile" aria-label="Open User Profile" onClick={() => { setPage('User Profile'); setError(''); setNotice(''); }}>{user?.name?.[0] || 'R'}</button></div></header>
        <div className="content">
          <div className="page-head"><div><div className="eyebrow">{new Date().toLocaleDateString('en-IN', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })}</div><h1>{user ? `Good ${new Date().getHours() < 12 ? 'morning' : new Date().getHours() < 17 ? 'afternoon' : 'evening'}, ${user.name.split(' ')[0]}` : 'Welcome to ResumeAI'} <span>✦</span></h1><p>{isRecruiter ? 'Here’s what’s happening across your hiring pipeline.' : 'Your next opportunity starts with a stronger match.'}</p></div>
            {user && !isRecruiter && <button className="primary" onClick={() => fileInputRef.current?.click()} disabled={actionLoading}><Upload size={17} /> Upload resume</button>}
            {user && isRecruiter && <button className="primary" onClick={() => setPage('Create Job')}><Plus size={17} /> Post a job</button>}
          </div>
          {error && <div className="alert"><AlertCircle size={16} /> {error}<button onClick={() => setError('')}>Dismiss</button></div>}
          {notice && <div className="success-notice"><CheckCircle2 size={16} /> {notice}<button onClick={() => setNotice('')}>Dismiss</button></div>}
          {loading && !dashboard ? <div className="loading"><LoaderCircle className="spin" /> Loading your workspace…</div> : renderContent()}
        </div>
      </main>
      {user && !isRecruiter && <input ref={fileInputRef} id="resumeFile" type="file" accept=".pdf,application/pdf" hidden onChange={uploadResume} />}
      {showAuth && <Auth mode={authMode} setMode={setAuthMode} onLogin={login} onRegister={register} loading={actionLoading} error={error} />}
    </div>
  );
}

createRoot(document.getElementById('root')).render(<App />);
