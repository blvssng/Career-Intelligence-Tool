# PostgreSQL persistence setup

## Current implementation

The ingestion service now connects source collection, pure processing and PostgreSQL persistence:

1. `process_job_records` validates and classifies source-adapter records.
2. `persist_processed_batch` writes raw source payloads, canonical jobs, source links and category assignments in one transaction.
3. `ingest_records` joins processing and persistence for supplied records.
4. `run_jooble_sync` fetches up to five Jooble result pages per run by default (configurable, with a hard cap), stops when the provider total or a short page is reached, normalises listings, persists accepted records and records a `pipeline_runs` history entry.
5. The runner updates `job_sources.last_checked_at`, `last_successful_sync_at` and `last_error` so source health is visible.

The persistence layer uses Python DB-API 2.0. The PostgreSQL driver is optional so the core test suite can run without a database server.

## Local setup

1. Create a PostgreSQL database using a local or free hosted PostgreSQL service.
2. Apply `database/schema.sql` to a new database.
3. Apply the migrations in order when upgrading an existing database: `001_allow_fingerprint_review.sql`, `002_source_sync_tracking.sql`, then `003_duplicate_review_cases.sql`.
4. Install the optional driver:

   ```bash
   pip install -r requirements-db.txt
   ```

5. Set the connection string in your local environment. Do not commit it:

   ```bash
   export DATABASE_URL='postgresql://USER:PASSWORD@HOST:5432/DATABASE'
   ```

6. Use `ingestion.database.connect_from_env()` to create a connection, then pass it with source-adapter records to `ingestion.service.ingest_records(connection, records)`. For a configured South African Jooble API key, the source runner is available as `python -m ingestion.runner`.

Use GitHub Actions or hosting-provider secrets for deployed environments. Never place database credentials in source files, sample data, logs or commits.

## Idempotency and duplicate handling

- Raw source records are upserted by `(source_id, external_id)`.
- Reprocessing a raw record updates its linked canonical job instead of inserting another one.
- A content fingerprint is a similarity hint, not a unique key.
- Cross-source fingerprint matches remain separate records for human review. They are not automatically merged.
- Each cross-source match group is upserted into `job_duplicate_review_cases`, with its fingerprint, reason, matched job IDs and source references. The case status can be tracked as `open`, `in_review`, `resolved` or `dismissed`.
- Repeated syncs refresh the existing review case rather than creating duplicate queue entries.
- Category assignments are upserted by job, category and classifier version.
- A batch commits as one transaction; an unexpected database error rolls back the batch.
- A record without a description is retained in `raw_job_records` with `processing_status='rejected'` and an explanatory error.
- Jooble pagination is bounded to five API calls per daily run by default to conserve the free country-key quota; `max_pages` can be configured up to 20 for controlled/manual runs.
- Pipeline `records_accepted` counts only canonical jobs successfully inserted or updated. Records rejected during adapter, processing or persistence stages are counted as rejected. Fingerprint review groups are reported separately from exact source-ID duplicates.

## Verification boundaries

Unit tests use a fake DB-API connection to verify transaction flow and error handling. GitHub Actions also starts a disposable PostgreSQL 16 service, applies the actual schema and runs integration tests for inserts, source-ID idempotency, separate cross-source fingerprint matches and transaction rollback. This verifies the current schema and persistence queries against a real PostgreSQL server in CI.

Before enabling production writes, repeat the smoke test against the chosen hosted PostgreSQL service and apply the migration if the database predates the revised schema. Do not use real candidate personal data in public test fixtures.