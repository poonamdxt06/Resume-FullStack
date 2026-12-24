RESUMEAI - PDF RESUME PREVIEW FIX

WHAT THIS UPDATE ADDS
1. Candidate -> My Resumes: Preview PDF button for each uploaded resume.
2. Candidate -> My Matches: Preview selected PDF and automatically display the analysed resume after a successful match.
3. Candidate -> My Applications: View the PDF attached to an application.
4. Recruiter -> Applications: View the candidate's submitted PDF.
5. Recruiter -> Candidates / Analytics: View a resume associated with that recruiter's job analysis.
6. Authenticated, permission-checked PDF streaming endpoint: GET /api/v1/resumes/<resume_id>/file.
7. Uploaded resumes display the original filename instead of the internal storage prefix.

INSTALLATION (WINDOWS)
1. Stop Flask and Vite using Ctrl+C in both terminal windows.
2. Make a backup copy of the existing files listed below.
3. Extract this ZIP.
4. Copy/replace the files into your project folder, preserving these paths:
   - api.py                                  -> project root\api.py
   - frontend\src\main.jsx                 -> project root\frontend\src\main.jsx
   - frontend\src\resumeai-pages.css      -> project root\frontend\src\resumeai-pages.css
5. Do NOT replace database.db, models.py, app.py, requirements.txt, or your uploads folder.
6. Start Flask from the project root:
      python app.py
7. In a second terminal:
      cd frontend
      npm run build
      npm run dev
8. Sign in as the candidate. Open My Resumes and click Preview PDF. Run a match in My Matches; the analysed PDF should also appear under the match form.
9. For recruiter preview, sign in to the recruiter account that owns the job. Open Applications or Candidates and click View resume.

IMPORTANT
- This update does not modify the database schema and does not delete uploaded files.
- Candidate users can view only their own PDFs.
- Recruiters can view only PDFs tied to applications or analyses for jobs owned by that recruiter.
- The browser PDF viewer works for PDF files. The user's browser may open the PDF in a new tab using the Open PDF link.
- Python syntax compilation and JSX parser checks passed in the patch environment. A complete Flask/SQLite runtime test and local Vite build were not run here because this environment does not have the project's Flask dependencies, local database, or frontend node_modules. Please run `npm run build` locally and confirm the preview with an existing uploaded PDF.
