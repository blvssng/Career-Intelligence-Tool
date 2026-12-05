"""Career Intelligence Streamlit dashboard. Run with: streamlit run app.py."""
from __future__ import annotations
import csv
import io
import json
import os
from datetime import datetime, timezone
import streamlit as st
from candidate_profile.validation import ProfileValidationError, validate_profile
from dashboard_data import fetch_dashboard_metrics, fetch_jobs, fetch_source_health, fetch_market_insights
from ingestion.database import connect_from_env, PersistenceError
from matching.engine import match_job_to_candidate, market_priority

st.set_page_config(page_title="Career Intelligence", page_icon="📊", layout="wide")
st.markdown("""
<style>
.block-container {padding-top: 2rem; padding-bottom: 3rem; max-width: 1440px;}
[data-testid="stMetric"] {background: var(--secondary-background-color);
border: 1px solid var(--border-color); padding: 16px; border-radius: 12px;}
</style>
""", unsafe_allow_html=True)
st.title("Career Intelligence")
st.caption("A focused job-discovery workspace for analytics, data engineering, data science and BI.")
database_url = os.getenv("DATABASE_URL", "").strip()
if not database_url:
    try:
        database_url = str(st.secrets.get("DATABASE_URL", "")).strip()
    except Exception:
        database_url = ""
database_configured = bool(database_url)
if database_configured:
    st.success("Live database mode · vacancy records are read from PostgreSQL")
else:
    st.info("Setup mode · no live database is connected yet. Configure DATABASE_URL to display collected vacancies.")

with st.sidebar:
    st.header("Discover roles")
    search = st.text_input("Search jobs, companies or skills")
    category = st.selectbox("Career area", ["All", "analytics", "engineering", "science", "bi"])
    level = st.selectbox("Experience level", ["All", "internship", "graduate", "entry", "junior", "associate", "intermediate", "senior", "lead", "principal", "manager"])
    arrangement = st.selectbox("Work arrangement", ["All", "remote", "hybrid", "onsite", "unspecified"])
    remote_scope = st.selectbox("Remote scope", ["All", "worldwide", "country", "region", "listed_countries", "unspecified"])
    country = st.text_input("Country code (optional)", max_chars=2, placeholder="ZA, US, GB…").strip().upper()
    st.divider()
    st.subheader("Candidate profile")
    profile_file = st.file_uploader("Upload your profile JSON", type=["json"])
    st.warning("Privacy note: on a hosted dashboard, an uploaded CV is transmitted to and processed by the hosting server. Do not upload a real CV or sensitive personal details to a public demo; use a sanitised profile or run the app locally.")

if country and (len(country) != 2 or not country.isascii() or not country.isalpha()):
    st.sidebar.warning("Enter a two-letter country code, or leave this blank for all countries.")
    country = ""

profile = None
if profile_file is not None:
    try:
        profile = json.load(profile_file)
        validate_profile(profile)
        st.sidebar.success("Profile structure validated")
    except (json.JSONDecodeError, ProfileValidationError) as exc:
        st.sidebar.error(f"Profile could not be used: {exc}")
        profile = None

if not database_configured:
    st.subheader("Your job workspace")
    st.markdown("""
The dashboard is ready to connect to the ingestion database. It will show real collected vacancies
only after a permitted source, database and credentials have been configured.

**What is needed to activate live listings**
- A persistent PostgreSQL database with database/schema.sql and migrations applied.
- A Jooble South African API key stored as a private deployment secret.
- Confirmation that the source's current terms permit the planned storage and display.
- A successful first ingestion run.

Jobicy is intentionally not enabled for public aggregation while its permission review is unresolved.
""")
    st.stop()

try:
    connection = connect_from_env(database_url)
    try:
        metrics = fetch_dashboard_metrics(connection)
        jobs = fetch_jobs(connection, search=search,
            category="" if category == "All" else category,
            experience_level="" if level == "All" else level,
            work_arrangement="" if arrangement == "All" else arrangement,
            remote_scope="" if remote_scope == "All" else remote_scope,
            country_code=country)
        source_health = fetch_source_health(connection)
        market = fetch_market_insights(connection)
        jobs.sort(key=lambda item: market_priority(item)["rank"])
    finally:
        connection.close()
except (PersistenceError, RuntimeError) as exc:
    st.error(f"Database connection failed: {exc}")
    st.stop()
except Exception as exc:
    st.error(f"Could not load dashboard data: {exc}")
    st.stop()

m1, m2, m3, m4 = st.columns(4)
m1.metric("Active vacancies", f"{metrics['active_jobs']:,}")
m2.metric("South African roles", f"{metrics['south_africa_jobs']:,}")
m3.metric("Posted in last 7 days", f"{metrics['posted_last_7_days']:,}")
m4.metric("Connected sources", f"{sum(1 for source in source_health if source['is_active']):,}")

tab_jobs, tab_saved, tab_sources, tab_market = st.tabs(["Explore vacancies", "Saved & applications", "Source health", "Market insights"])
with tab_jobs:
    st.subheader("Relevant opportunities")
    st.caption(f"Showing {len(jobs)} active vacancy records · source links are retained")
    if not jobs:
        st.warning("No vacancies match these filters. Try broadening your search or check source health.")
    for job in jobs:
        sources = job.get("sources") or []
        source_names = ", ".join(item.get("name", "Source") for item in sources) or "Source not recorded"
        with st.container(border=True):
            top = st.columns([5, 1])
            top[0].markdown(f"### {job['title']}")
            top[0].write(f"**{job['company']}** · {job.get('location_text') or 'Location not specified'}")
            top[1].caption(job.get("experience_level") or "Unspecified")
            labels = [str(item.get("category", "")).upper() for item in (job.get("category_assignments") or [])]
            st.caption(" · ".join(labels + [str(job.get("work_arrangement") or "unspecified").title(), market_priority(job)["label"], source_names]))
            if profile:
                result = match_job_to_candidate(profile, job)
                if result["score"] is not None:
                    st.write(f"**Evidence-fit score: {result['score']:.1f}/100** · Eligibility: **{result['eligibility']['status']}**")
                    st.caption(result["score_meaning"])
                    if result["missing_required_skills"]:
                        st.caption("Required skills not evidenced in profile: " + ", ".join(result["missing_required_skills"]))
                else:
                    st.caption("Match score unavailable: insufficient structured evidence.")
            with st.expander("Vacancy details and evidence"):
                st.write(job.get("description") or "No description supplied.")
                st.write(f"**Remote scope:** {job.get('remote_scope') or 'unspecified'}")
                eligible_countries = job.get("eligible_country_codes") or []
                st.write(f"**Explicit eligible countries:** {', '.join(eligible_countries) if eligible_countries else 'Not supplied by source'}")
                if job.get("work_authorisation_notes"):
                    st.write(f"**Work authorisation:** {job['work_authorisation_notes']}")
                skill_labels = [f"{item.get('name', '')} ({item.get('requirement_type', 'mentioned')})" for item in job.get('job_skills') or []]
                st.write(f"**Structured skills:** {', '.join(skill_labels) or 'Not structured by source'}")
                for source in sources:
                    if source.get("url"):
                        st.markdown(f"[Open original listing — {source.get('name', 'source')}]({source['url']})")
                if not sources and job.get("source_url"):
                    st.markdown(f"[Open vacancy source]({job['source_url']})")
            if st.button("Save vacancy", key=f"save-{job['id']}"):
                saved = st.session_state.setdefault("saved_jobs", {})
                saved[job["id"]] = {"job_id": job["id"], "title": job["title"],
                    "company": job["company"], "source_url": job.get("source_url") or "",
                    "status": "saved", "saved_at": datetime.now(timezone.utc).isoformat()}
                st.toast("Saved to this session")

with tab_saved:
    st.subheader("Saved vacancies and application tracker")
    st.caption("Tracker changes are session-only in this version. Export before closing the session.")
    saved = st.session_state.setdefault("saved_jobs", {})
    if not saved:
        st.info("Save a vacancy from Explore vacancies to start your tracker.")
    else:
        for job_id, item in list(saved.items()):
            cols = st.columns([4, 2, 1])
            cols[0].write(f"**{item['title']}** · {item['company']}")
            choices = ["saved", "preparing", "applied", "assessment", "interview", "offer", "rejected", "withdrawn", "archived"]
            item["status"] = cols[1].selectbox("Status", choices, index=choices.index(item["status"]), key=f"status-{job_id}", label_visibility="collapsed")
            if cols[2].button("Remove", key=f"remove-{job_id}"):
                del saved[job_id]
                st.rerun()
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=["job_id", "title", "company", "source_url", "status", "saved_at"])
        writer.writeheader()
        writer.writerows(saved.values())
        st.download_button("Export application tracker (CSV)", output.getvalue(), "career_intelligence_tracker.csv", "text/csv")

with tab_sources:
    st.subheader("Source freshness and health")
    if not source_health:
        st.info("No sources have synced to this database yet.")
    for source in source_health:
        with st.container(border=True):
            st.write(f"**{source['name']}** · {'Active' if source['is_active'] else 'Disabled'}")
            st.caption(f"Last checked: {source.get('last_checked_at') or 'Never'}")
            st.caption(f"Last successful sync: {source.get('last_successful_sync_at') or 'Never'}")
            if source.get("last_error"):
                st.error(source["last_error"])

with tab_market:
    st.subheader("Data-career market signals")
    st.caption("Aggregates are calculated from active vacancies currently stored in this database. They reflect source coverage, not the entire labour market.")
    left, right = st.columns(2)
    with left:
        st.markdown("**Vacancies by career area**")
        if market["categories"]:
            st.bar_chart({"Vacancies": {row["label"]: row["vacancies"] for row in market["categories"]}})
        else:
            st.info("No category assignments are available yet.")
        st.markdown("**Most requested structured skills**")
        if market["skills"]:
            st.bar_chart({"Vacancies": {row["label"]: row["vacancies"] for row in market["skills"]}})
        else:
            st.info("No structured skill evidence is available yet.")
    with right:
        st.markdown("**Vacancies by country**")
        if market["countries"]:
            st.bar_chart({"Vacancies": {row["label"]: row["vacancies"] for row in market["countries"]}})
        else:
            st.info("No country data is available yet.")
        st.markdown("**Experience levels**")
        if market["experience"]:
            st.bar_chart({"Vacancies": {row["label"]: row["vacancies"] for row in market["experience"]}})
        else:
            st.info("No experience-level data is available yet.")
    st.markdown("**Weekly posting trend**")
    if market["weekly_postings"]:
        st.line_chart({"Vacancies": {row["label"]: row["vacancies"] for row in market["weekly_postings"]}})
    else:
        st.info("No posting-date history is available yet.")
