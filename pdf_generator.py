"""
pdf_generator.py
ReportLab PDF report generation for Resume Screening & Job Matching System
GLA University — MCA Semester IV Major Project
"""

import io
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                 Table, TableStyle, HRFlowable, KeepTogether)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT


# ── Colour palette ────────────────────────────────────────────────────────────
BLUE   = colors.HexColor("#1e40af")
INDIGO = colors.HexColor("#4f46e5")
GREEN  = colors.HexColor("#16a34a")
RED    = colors.HexColor("#dc2626")
ORANGE = colors.HexColor("#ea580c")
YELLOW = colors.HexColor("#ca8a04")
GRAY   = colors.HexColor("#374151")
LGRAY  = colors.HexColor("#6b7280")
VLIGHT = colors.HexColor("#f0f9ff")
WHITE  = colors.white


def _styles():
    """Build and return a dict of named ParagraphStyles."""
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "RPTitle", parent=base["Normal"], fontSize=22,
            textColor=BLUE, spaceAfter=4, alignment=TA_CENTER,
            fontName="Helvetica-Bold"),
        "subtitle": ParagraphStyle(
            "RPSubtitle", parent=base["Normal"], fontSize=10,
            textColor=LGRAY, spaceAfter=4, alignment=TA_CENTER),
        "section": ParagraphStyle(
            "RPSection", parent=base["Normal"], fontSize=13,
            textColor=BLUE, spaceBefore=14, spaceAfter=6,
            fontName="Helvetica-Bold"),
        "body": ParagraphStyle(
            "RPBody", parent=base["Normal"], fontSize=10,
            textColor=GRAY, spaceAfter=4, leading=15),
        "bullet": ParagraphStyle(
            "RPBullet", parent=base["Normal"], fontSize=10,
            textColor=GRAY, spaceAfter=3, leftIndent=16, leading=15),
        "small": ParagraphStyle(
            "RPSmall", parent=base["Normal"], fontSize=9,
            textColor=LGRAY, spaceAfter=2),
        "score": ParagraphStyle(
            "RPScore", parent=base["Normal"], fontSize=20,
            spaceAfter=6, alignment=TA_CENTER, fontName="Helvetica-Bold"),
    }


def _score_color(score):
    """Return a ReportLab color based on numeric score."""
    if score >= 75:
        return GREEN
    elif score >= 50:
        return YELLOW
    elif score >= 25:
        return ORANGE
    return RED


def _hr(story):
    story.append(HRFlowable(width="100%", thickness=1,
                              color=colors.HexColor("#e5e7eb")))
    story.append(Spacer(1, 8))


def _section_table(data_rows, col_widths=None):
    """Create a simple two-column info table."""
    if col_widths is None:
        col_widths = [2.2 * inch, 4.3 * inch]
    t = Table(data_rows, colWidths=col_widths)
    t.setStyle(TableStyle([
        ("FONTSIZE",    (0, 0), (-1, -1), 10),
        ("TEXTCOLOR",   (0, 0), (0, -1),  LGRAY),
        ("TEXTCOLOR",   (1, 0), (1, -1),  GRAY),
        ("FONTNAME",    (0, 0), (0, -1),  "Helvetica-Bold"),
        ("VALIGN",      (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING",  (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1),
         [colors.HexColor("#fafafa"), WHITE]),
    ]))
    return t


def generate_pdf_report(analysis, resume, job, candidate_name=""):
    """
    Generate a complete PDF analysis report.

    Parameters
    ----------
    analysis : Analysis model instance (or dict)
    resume   : Resume model instance (or dict)
    job      : Job model instance (or dict)
    candidate_name : str

    Returns
    -------
    io.BytesIO — seeked to 0, ready to send
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=letter,
        rightMargin=0.75 * inch, leftMargin=0.75 * inch,
        topMargin=0.75 * inch,  bottomMargin=0.75 * inch
    )

    S = _styles()
    story = []

    # ── COVER ──────────────────────────────────────────────────────────────
    story.append(Spacer(1, 0.3 * inch))
    story.append(Paragraph("AI-Powered Resume Screening", S["title"]))
    story.append(Paragraph("& Job Matching System — Analysis Report", S["title"]))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "GLA University | Centre for Distance and Online Education | MCA Semester IV",
        S["subtitle"]))
    story.append(Paragraph(
        f"Generated: {datetime.utcnow().strftime('%d %B %Y, %H:%M UTC')}",
        S["subtitle"]))
    story.append(Spacer(1, 12))
    story.append(HRFlowable(width="100%", thickness=2, color=BLUE))
    story.append(Spacer(1, 16))

    # ── 1. CANDIDATE INFORMATION ────────────────────────────────────────────
    story.append(Paragraph("1. Candidate Information", S["section"]))
    cname = candidate_name or getattr(resume, "candidate_name", "Not detected")
    cemail = getattr(resume, "candidate_email", "Not detected")
    cphone = getattr(resume, "candidate_phone", "Not detected")
    cfile  = getattr(resume, "filename", "—")
    uploaded = getattr(resume, "uploaded_at", "—")
    if uploaded and uploaded != "—":
        try:
            uploaded = uploaded.strftime("%d %b %Y")
        except Exception:
            pass

    story.append(_section_table([
        ["Candidate Name:", cname],
        ["Email:",          cemail],
        ["Phone:",          cphone],
        ["Resume File:",    cfile],
        ["Upload Date:",    str(uploaded)],
    ]))
    story.append(Spacer(1, 10))
    _hr(story)

    # ── 2. JOB INFORMATION ─────────────────────────────────────────────────
    story.append(Paragraph("2. Target Job", S["section"]))
    jtitle   = getattr(job, "title",           "—")
    jcompany = getattr(job, "company",         "—")
    jloc     = getattr(job, "location",        "Not specified")
    jtype    = getattr(job, "employment_type", "Not specified")
    jedu     = getattr(job, "education_req",   "Not specified")
    jexp     = getattr(job, "experience_req",  "Not specified")

    story.append(_section_table([
        ["Job Title:",         jtitle],
        ["Company:",           jcompany],
        ["Location:",          jloc],
        ["Employment Type:",   jtype],
        ["Education Req.:",    jedu],
        ["Experience Req.:",   jexp],
    ]))
    story.append(Spacer(1, 10))
    _hr(story)

    # ── 3. OVERALL MATCH SCORE ──────────────────────────────────────────────
    story.append(Paragraph("3. Overall Match Score", S["section"]))

    final = getattr(analysis, "final_score", 0)
    sc = _score_color(final)
    label = getattr(analysis, "score_label", "")
    story.append(Paragraph(
        f'<font color="#{sc.hexval()[1:]}"><b>{final}%</b></font>  —  {label}',
        S["score"]))
    story.append(Spacer(1, 8))

    # Score breakdown table
    ts  = getattr(analysis, "text_similarity",  0)
    sks = getattr(analysis, "skill_score",       0)
    kws = getattr(analysis, "keyword_score",     0)
    cs  = getattr(analysis, "content_score",     0)
    es  = getattr(analysis, "experience_score",  0)
    eds = getattr(analysis, "education_score",   0)

    breakdown_data = [
        ["Score Component", "Value", "Weight", "Contribution"],
        ["Text Similarity (TF-IDF + Cosine)", f"{ts}%",  "30%", f"{round(ts*0.30,1)}"],
        ["Skill Match Score",                  f"{sks}%", "35%", f"{round(sks*0.35,1)}"],
        ["Keyword Coverage Score",             f"{kws}%", "20%", f"{round(kws*0.20,1)}"],
        ["Resume Content Score",               f"{cs}%",  "10%", f"{round(cs*0.10,1)}"],
        ["Experience Match (heuristic)",       f"{es}%",  "5%",  f"{round(es*0.05,1)}"],
        ["Education Match (display only)",     f"{eds}%", "—",   "—"],
        ["FINAL WEIGHTED SCORE",               f"{final}%", "100%", f"{final}"],
    ]
    bt = Table(breakdown_data, colWidths=[3.0*inch, 0.9*inch, 0.8*inch, 1.1*inch])
    bt.setStyle(TableStyle([
        ("BACKGROUND",   (0, 0),  (-1, 0),  BLUE),
        ("TEXTCOLOR",    (0, 0),  (-1, 0),  WHITE),
        ("FONTNAME",     (0, 0),  (-1, 0),  "Helvetica-Bold"),
        ("BACKGROUND",   (0, -1), (-1, -1), INDIGO),
        ("TEXTCOLOR",    (0, -1), (-1, -1), WHITE),
        ("FONTNAME",     (0, -1), (-1, -1), "Helvetica-Bold"),
        ("FONTSIZE",     (0, 0),  (-1, -1), 9),
        ("ALIGN",        (1, 0),  (-1, -1), "CENTER"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -2), [VLIGHT, WHITE]),
        ("GRID",         (0, 0),  (-1, -1), 0.5, colors.HexColor("#d1d5db")),
        ("TOPPADDING",   (0, 0),  (-1, -1), 6),
        ("BOTTOMPADDING",(0, 0),  (-1, -1), 6),
    ]))
    story.append(bt)
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "Note: Score weights above are project-defined for academic demonstration "
        "purposes and are not scientifically validated against a benchmark dataset.",
        S["small"]))
    story.append(Spacer(1, 10))
    _hr(story)

    # ── 4. ROLE ANALYSIS ───────────────────────────────────────────────────
    story.append(Paragraph("4. Role Analysis", S["section"]))
    r_role = getattr(analysis, "resume_role", "Not detected")
    j_role = getattr(analysis, "job_role",    "Not detected")
    match_msg = ("Roles match — candidate profile aligns with job requirements."
                 if r_role == j_role
                 else f"Role mismatch — candidate profile is '{r_role}' but "
                      f"job targets '{j_role}'. Tailoring recommended.")
    story.append(_section_table([
        ["Candidate Profile Role:", r_role],
        ["Target Job Role:",        j_role],
        ["Role Compatibility:",     match_msg],
    ]))
    story.append(Spacer(1, 10))
    _hr(story)

    # ── 5. SKILLS ANALYSIS ─────────────────────────────────────────────────
    story.append(Paragraph("5. Skills Analysis", S["section"]))
    matching = getattr(analysis, "matching_skills", [])
    missing  = getattr(analysis, "missing_skills",  [])
    r_skills = getattr(resume, "skills", [])

    story.append(Paragraph(f"<b>Candidate Skills ({len(r_skills)}):</b>",  S["body"]))
    story.append(Paragraph(", ".join(r_skills) or "None detected", S["body"]))
    story.append(Spacer(1, 4))
    story.append(Paragraph(f"<b>Matching Skills ({len(matching)}):</b>", S["body"]))
    story.append(Paragraph(", ".join(matching) or "None", S["body"]))
    story.append(Spacer(1, 4))
    story.append(Paragraph(f"<b>Missing Skills ({len(missing)}):</b>", S["body"]))
    story.append(Paragraph(", ".join(missing) or "None — excellent coverage!", S["body"]))
    story.append(Spacer(1, 10))
    _hr(story)

    # ── 6. KEYWORD ANALYSIS ────────────────────────────────────────────────
    story.append(Paragraph("6. Keyword Analysis", S["section"]))
    mk = getattr(analysis, "missing_keywords", [])
    story.append(Paragraph("<b>Missing Keywords from Job Description:</b>", S["body"]))
    if mk:
        for kw in mk:
            story.append(Paragraph(f"• {kw}", S["bullet"]))
    else:
        story.append(Paragraph("No critical keywords missing.", S["body"]))
    story.append(Spacer(1, 10))
    _hr(story)

    # ── 7. AI SUGGESTIONS ──────────────────────────────────────────────────
    story.append(Paragraph("7. AI-Assisted Improvement Suggestions", S["section"]))
    sugs = getattr(analysis, "suggestions", [])
    if sugs:
        for sug in sugs:
            story.append(Paragraph(f"• {sug}", S["bullet"]))
    else:
        story.append(Paragraph("No specific suggestions generated.", S["body"]))
    story.append(Spacer(1, 10))
    _hr(story)

    # ── 8. LEARNING RESOURCES ──────────────────────────────────────────────
    story.append(Paragraph("8. Recommended Learning Resources", S["section"]))
    resources = getattr(analysis, "resources", [])
    if resources:
        for res in resources:
            story.append(Paragraph(
                f"• <b>{res['skill']}</b>: {res['url']}", S["bullet"]))
    else:
        story.append(Paragraph(
            "No specific learning resources needed — skills coverage is strong!",
            S["body"]))
    story.append(Spacer(1, 16))

    # ── FOOTER ─────────────────────────────────────────────────────────────
    story.append(HRFlowable(width="100%", thickness=1, color=BLUE))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "This report was generated by the AI-Powered Resume Screening & Job Matching System "
        "— MCA Semester IV Major Project, GLA University CDOE. "
        "The system is an academic demonstration tool and does not make final hiring decisions.",
        S["small"]))

    doc.build(story)
    buffer.seek(0)
    return buffer
