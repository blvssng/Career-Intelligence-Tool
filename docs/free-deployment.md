# Free deployment guide

This deployment path is designed for a $0/month prototype. Free quotas and terms can change, so recheck provider limits before relying on the service.

## Suggested free stack

| Component | Service | Current free allowance / caveat |
|---|---|---|
| Streamlit app | Streamlit Community Cloud | Free hosting connected to GitHub; shared resource limits apply. Community Cloud currently hosts apps in the United States. |
| PostgreSQL | Neon Free | Current documentation lists 1 GB storage per project, 100 CU-hours per project/month, 5 GB public network transfer, and scale-to-zero after 5 minutes idle. |
| Scheduled ingestion | GitHub Actions | Use the repository's opt-in daily workflow; schedule execution is best-effort and requires repository secrets. |

Sources: [Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud), [Community Cloud limitations](https://docs.streamlit.io/deploy/streamlit-community-cloud/status), [Neon free-plan quotas](https://neon.com/docs/introduction/plans) and [Neon free-plan FAQ](https://neon.com/docs/introduction/limits).

Neon is a good first fit for this small PostgreSQL prototype because it offers a free PostgreSQL database and scales compute to zero when idle. The database may take a short time to wake up after inactivity. Monitor compute and network quotas; do not assume the free tier is an unlimited production service.

## 1. Create the database

1. Create a Neon account and a free PostgreSQL project.
2. Copy the pooled connection string from the Neon dashboard. Treat it as a password.
3. Open the Neon SQL Editor and apply `database/schema.sql` to a new database.
4. For an existing database, apply migrations in order as described in [database persistence](database-persistence.md).
5. Keep a private copy of the connection string. Never commit it to GitHub or paste it into chat.

## 2. Deploy the Streamlit dashboard

1. Sign in to [Streamlit Community Cloud](https://share.streamlit.io/) with GitHub.
2. Create an app from this repository.
3. Select branch `main` and main file `app.py`. Phase 4 has been merged into `main`; do not deploy the retired feature branch.
4. The root `requirements.txt` includes the optional dashboard and PostgreSQL dependencies.
5. In the app's Secrets settings, add:

   ```toml
   DATABASE_URL = "postgresql://YOUR_NEON_CONNECTION_STRING"
   ```

6. Save and reboot the app. The dashboard should show live database metrics. If the database is empty, it should show no vacancies rather than invent sample listings.

The app reads the connection string from Streamlit secrets or the DATABASE_URL environment variable. Do not add the secret to a repository file.

## 3. Configure daily ingestion separately

Streamlit app secrets are not automatically available to GitHub Actions. In GitHub repository Settings → Secrets and variables → Actions, add:
- Secret `DATABASE_URL`: the same Neon PostgreSQL connection string.
- Secret `JOOBLE_API_KEY`: the Jooble country-specific South African API key.

Only after the API key exists and Jooble's current terms have been checked for the planned storage, display and linking use, add repository variable `ENABLE_DAILY_INGESTION=true`. The scheduled workflow runs at 04:00 UTC (about 06:00 SAST) and can be triggered manually. GitHub scheduled runs are best-effort, not a guaranteed exact-time service.

Do not enable Jobicy for public aggregation until the permission review is complete. Do not configure paid sources or services for this $0 prototype.

## 4. Privacy and public-app warning

- Streamlit Community Cloud currently hosts apps in the United States. A candidate profile uploaded to a hosted app is transmitted to and processed by that hosting environment, even though this first dashboard does not write it to PostgreSQL.
- Do not upload a real CV, identity document, contact details or other sensitive personal data to a public hosted instance. Use a fictional/sanitised profile for a public demo, or run the app locally for private profile matching.
- The first application tracker is session-only and can be exported to CSV. It is not a secure multi-user application-management system.
- The dashboard currently has no login or user-specific access control. Do not place private candidate records in a publicly accessible database.
- The public repository must contain no real candidate profile, credentials, API keys or database URLs.

## 5. Activation checklist

- [ ] Neon database created on the free plan.
- [ ] Schema and migrations applied.
- [ ] Streamlit Community Cloud app created from `main` with `app.py` as the entrypoint.
- [ ] DATABASE_URL stored in Streamlit app secrets.
- [ ] Dashboard can connect and reports an empty database honestly.
- [ ] Jooble key obtained and terms reviewed.
- [ ] GitHub Actions secrets configured.
- [ ] Daily workflow enabled only after the above checks.
- [ ] First manual ingestion succeeds and source freshness is visible.
- [ ] Public deployment uses only fictional/sanitised candidate data.
