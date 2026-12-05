# Dashboard setup and operating notes

## What is implemented

The first Streamlit interface is available in the repository root as app.py. It provides:
- Vacancy browsing with search, career category, experience, work-arrangement, remote-scope and unrestricted two-letter country-code filters.
- Vacancy detail panels with original source links and structured skill/category evidence, explicitly labelling required, preferred and merely mentioned skills.
- Optional candidate-profile JSON upload with structural validation.
- Deterministic match explanations and a separate eligibility status.
- Source freshness and last-error visibility.
- Aggregate market insights for category, country, experience level, structured skill demand and weekly posting trends.
- A session-only saved-job/application tracker with CSV export.

## Run locally

1. Create and configure PostgreSQL using the instructions in [database persistence](database-persistence.md).
2. Install the optional database and UI dependencies:

   ```bash
   pip install -r requirements-db.txt
   pip install -r requirements-app.txt
   ```

3. Set DATABASE_URL in your local shell or a private environment file.
4. Start the dashboard:

   ```bash
   streamlit run app.py
   ```

The dashboard does not run schema migrations automatically. Apply the schema and migrations deliberately before starting it.

## Privacy and limitations

- Candidate profiles uploaded through the interface are processed in Streamlit's server-side session; they are not inserted into PostgreSQL by this initial dashboard. The file is still transmitted to the hosting server. Do not upload sensitive CVs to a public hosted deployment; use a sanitised profile or run locally.
- Saved jobs and application statuses are session-only. Export the CSV before ending the session.
- The dashboard queries persisted vacancy records; it does not manufacture listings or silently substitute fictional sample jobs.
- Vacancy records are read-only in this version. Source links remain visible so the user can continue at the original publisher.
- A match score is an evidence-fit index, not a hiring probability. Eligibility remains separate and may be unknown. Geographic market ordering keeps South African roles in a dedicated local group and orders international remote roles US, UK, Europe, then other markets.
- No automatic application submission is provided.

## Live activation prerequisites

Live listings require a persistent PostgreSQL database, applied schema/migrations, a source API key stored as a secret, a confirmed source terms review, and a successful ingestion run. Jobicy remains disabled for public aggregation pending permission review.
