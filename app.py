"""
app.py
AI Resume Analyzer — Streamlit entry point.

Features:
- Authentication (register/login) backed by SQLite
- Resume upload + PDF parsing
- ATS friendliness scoring
- Skill extraction
- Job description (JD) matching
- Actionable resume suggestions
- Downloadable PDF report
- Per-user analysis history
"""

import json
from pathlib import Path

import streamlit as st

from src.database import DatabaseManager
from src.auth import AuthManager
from src.resume_parser import ResumeParser
from src.skill_extractor import SkillExtractor
from src.ats_scorer import ATSScorer
from src.jd_matcher import JDMatcher
from src.suggestion_engine import SuggestionEngine
from src.report_generator import ReportGenerator

BASE_DIR = Path(__file__).resolve().parent
SKILLS_PATH = BASE_DIR / "data" / "skills.json"
DB_PATH = BASE_DIR / "resume_analyzer.db"

st.set_page_config(page_title="AI Resume Analyzer", page_icon="📄", layout="wide")


@st.cache_resource
def get_services():
    db = DatabaseManager(str(DB_PATH))
    auth = AuthManager(db)
    parser = ResumeParser()
    skill_extractor = SkillExtractor(str(SKILLS_PATH))
    scorer = ATSScorer()
    matcher = JDMatcher(skill_extractor)
    suggester = SuggestionEngine()
    return {
        "db": db, "auth": auth, "parser": parser, "skill_extractor": skill_extractor,
        "scorer": scorer, "matcher": matcher, "suggester": suggester,
    }


def init_session_state():
    defaults = {
        "logged_in": False,
        "user": None,
        "analysis": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def render_auth_page(auth: AuthManager):
    st.title("📄 AI Resume Analyzer")
    st.caption("Upload your resume, get an ATS score, match it to a job description, and get concrete suggestions.")

    tab_login, tab_register = st.tabs(["Log in", "Create account"])

    with tab_login:
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Log in", use_container_width=True)
            if submitted:
                success, message, user = auth.login(username, password)
                if success:
                    st.session_state.logged_in = True
                    st.session_state.user = user
                    st.rerun()
                else:
                    st.error(message)

    with tab_register:
        with st.form("register_form"):
            new_username = st.text_input("Choose a username")
            new_email = st.text_input("Email")
            new_password = st.text_input("Choose a password", type="password")
            submitted = st.form_submit_button("Create account", use_container_width=True)
            if submitted:
                success, message = auth.register(new_username, new_email, new_password)
                if success:
                    st.success(message)
                else:
                    st.error(message)


def render_sidebar(services):
    with st.sidebar:
        st.markdown(f"**Logged in as:** {st.session_state.user['username']}")
        if st.button("Log out", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.user = None
            st.session_state.analysis = None
            st.rerun()

        st.divider()
        st.subheader("Past analyses")
        history = services["db"].get_history_for_user(st.session_state.user["id"])
        if not history:
            st.caption("No analyses yet.")
        for record in history[:10]:
            st.caption(
                f"{record['created_at'][:16].replace('T', ' ')} — "
                f"ATS {record['ats_score']} | JD {record['jd_match_score'] or '—'} — "
                f"{record['resume_filename']}"
            )


def run_analysis(services, resume_file, jd_text: str):
    parser = services["parser"]
    skill_extractor = services["skill_extractor"]
    scorer = services["scorer"]
    matcher = services["matcher"]
    suggester = services["suggester"]

    parsed_resume = parser.parse(resume_file)
    extracted_skills = skill_extractor.extract_skills(parsed_resume["raw_text"])
    ats_result = scorer.score(parsed_resume, extracted_skills)

    jd_result = None
    if jd_text and jd_text.strip():
        jd_result = matcher.match(parsed_resume["raw_text"], jd_text)

    suggestions = suggester.generate(ats_result, jd_result, parsed_resume["raw_text"])

    return {
        "parsed_resume": parsed_resume,
        "extracted_skills": extracted_skills,
        "ats_result": ats_result,
        "jd_result": jd_result,
        "suggestions": suggestions,
    }


def render_score_gauge(label: str, score: float, max_score: float = 100):
    st.metric(label, f"{score:.1f} / {max_score:.0f}")
    st.progress(min(max(score / max_score, 0), 1))


def render_dashboard(services):
    st.title("📄 AI Resume Analyzer")
    render_sidebar(services)

    col_upload, col_jd = st.columns(2)
    with col_upload:
        resume_file = st.file_uploader("Upload your resume (PDF)", type=["pdf"])
    with col_jd:
        jd_text = st.text_area("Paste a job description (optional, for JD matching)", height=180)

    analyze_clicked = st.button("Analyze Resume", type="primary", disabled=resume_file is None)

    if analyze_clicked and resume_file is not None:
        with st.spinner("Parsing resume and running analysis..."):
            result = run_analysis(services, resume_file, jd_text)
            result["filename"] = resume_file.name
            st.session_state.analysis = result

            services["db"].save_analysis(
                user_id=st.session_state.user["id"],
                resume_filename=resume_file.name,
                ats_score=result["ats_result"]["total_score"],
                jd_match_score=result["jd_result"]["overall_match_score"] if result["jd_result"] else None,
                extracted_skills=json.dumps(result["extracted_skills"]),
                missing_skills=json.dumps(result["jd_result"]["missing_skills"] if result["jd_result"] else []),
            )

    analysis = st.session_state.analysis
    if not analysis:
        st.info("Upload a PDF resume and click **Analyze Resume** to get started.")
        return

    st.divider()
    ats_result = analysis["ats_result"]
    jd_result = analysis["jd_result"]
    extracted_skills = analysis["extracted_skills"]

    metric_cols = st.columns(2 if jd_result else 1)
    with metric_cols[0]:
        render_score_gauge("ATS Score", ats_result["total_score"])
    if jd_result:
        with metric_cols[1]:
            render_score_gauge("JD Match Score", jd_result["overall_match_score"])

    tab_breakdown, tab_skills, tab_jd, tab_suggestions = st.tabs(
        ["ATS Breakdown", "Extracted Skills", "JD Match Detail", "Suggestions"]
    )

    with tab_breakdown:
        for category, value in ats_result["breakdown"].items():
            st.write(f"**{category.replace('_', ' ').title()}**: {value}")
        if ats_result["feedback"]:
            st.warning("\n\n".join(ats_result["feedback"]))

    with tab_skills:
        st.write("**Technical skills detected:**")
        st.write(", ".join(extracted_skills["technical"]) or "None detected")
        st.write("**Soft skills detected:**")
        st.write(", ".join(extracted_skills["soft"]) or "None detected")

    with tab_jd:
        if jd_result:
            st.write(f"Text similarity: **{jd_result['text_similarity']}%**")
            st.write(f"Skill overlap: **{jd_result['skill_match_percentage']}%**")
            st.write("**Matched skills:**", ", ".join(jd_result["matched_skills"]) or "None")
            st.write("**Missing skills:**", ", ".join(jd_result["missing_skills"]) or "None")
        else:
            st.caption("Paste a job description above and re-run analysis to see JD match details.")

    with tab_suggestions:
        for s in analysis["suggestions"]:
            icon = "🔴" if s["priority"] == "High" else ("🟡" if s["priority"] == "Medium" else "🟢")
            st.markdown(f"{icon} **[{s['category']}]** {s['suggestion']}")

    st.divider()
    st.info("📄 PDF report generation is temporarily disabled.")


def main():
    services = get_services()
    init_session_state()

    if not st.session_state.logged_in:
        render_auth_page(services["auth"])
    else:
        render_dashboard(services)


if __name__ == "__main__":
    main()
