# ResumeAI — Full-stack upgrade (MCA Semester IV)

This upgrade preserves the original Flask/Jinja application and NLP engine while adding a React/Vite SPA and a versioned REST API. The SPA uses per-tab `sessionStorage` bearer tokens, so signing into Recruiter in one tab and Candidate in another does not overwrite the other tab’s API identity.

## Requirements
- Python 3.10+
- Node.js 20+ and npm

## Backend
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:SECRET_KEY = "replace-with-a-long-random-secret"
python app.py
```
API: `http://127.0.0.1:5000/api/v1/health`

## React frontend
Open a second terminal:
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. The frontend calls the Flask API on port 5000.

## Tab-isolated sign-in
The React client stores its signed API token in `sessionStorage` (not `localStorage`). `sessionStorage` is scoped to a browser tab. Open the SPA in two tabs; sign in as Recruiter in one and Candidate in the other. Avoid sharing/duplicating a tab after sign-in if the browser copies its session state.

## API endpoints currently implemented
- `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `GET /api/v1/auth/me`
- `GET /api/v1/dashboard`
- `GET /api/v1/jobs`, `POST /api/v1/jobs` (recruiter)
- `GET /api/v1/resumes`, `POST /api/v1/resumes` (candidate PDF upload)
- `POST /api/v1/analyses`, `GET /api/v1/analyses`
- `GET /api/v1/health`

## Notes before production
This is an academic development build. Configure a strong `SECRET_KEY`, enable HTTPS, add CSRF/origin protections as appropriate, malware-scan uploads, add rate limits, and use a managed database before deployment. The current SPA dashboard chart is marked illustrative; replace it with persisted event data before claiming historical analytics. Existing legacy Jinja pages remain available at port 5000.
