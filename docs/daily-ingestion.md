# Daily ingestion automation

The scheduled workflow is `.github/workflows/daily-ingestion.yml`.

## Schedule

- Runs daily at 04:00 UTC, approximately 06:00 South African Standard Time.
- Can also be started manually with GitHub Actions workflow dispatch.
- GitHub schedule events are best-effort and may be delayed. They do not guarantee exact execution time.

## Enable only after prerequisites are met

Before enabling it:

1. Provision a persistent PostgreSQL database and apply `database/schema.sql` plus any required migrations.
2. Obtain a Jooble South African API key.
3. Review and confirm Jooble's current terms for the intended storage, display and linking use.
4. Add repository secrets `DATABASE_URL` and `JOOBLE_API_KEY`.
5. Add repository variable `ENABLE_DAILY_INGESTION` with value `true`.
6. Optional repository variables: `JOOBLE_API_BASE_URL`, `JOOBLE_LOCATION` and `JOOBLE_KEYWORDS`.

If the enable variable is not `true`, the workflow emits a configuration reminder and does not contact a source. If enabled but required secrets are missing, the workflow fails clearly rather than pretending a sync occurred.

## Scope and safety

The current scheduled workflow only invokes Jooble. Jobicy is not enabled because its public aggregation permission review is unresolved. The runner records successful, partial and failed syncs; a failed fetch does not mark existing vacancies closed. No applications are submitted automatically.

## Monitoring

Open the repository's Actions tab and inspect the `Daily job ingestion` run. The database `pipeline_runs` table stores each source run, counts, status and error summary. `job_sources` stores last checked, last successful sync and last error.