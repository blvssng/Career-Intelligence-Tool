"""PostgreSQL persistence for processed Career Intelligence job batches.

Uses Python DB-API 2.0 without importing a PostgreSQL driver at module load.
Supply an open connection (for example psycopg) so unit tests can use a fake
connection without requiring a live database service.
"""
from __future__ import annotations

import json
import os
from typing import Any


class PersistenceError(RuntimeError):
    """Raised when a batch cannot be safely persisted."""


def connect_from_env(database_url: str | None = None):
    """Create a psycopg connection from an explicit URL or DATABASE_URL."""
    database_url = (database_url or os.environ.get("DATABASE_URL", "")).strip()
    if not database_url:
        raise PersistenceError("DATABASE_URL is not configured")
    try:
        import psycopg
    except ImportError as exc:
        raise PersistenceError(
            "PostgreSQL driver missing; install psycopg[binary] to connect"
        ) from exc
    return psycopg.connect(database_url)


def _one(cursor, sql: str, params: tuple[Any, ...]):
    cursor.execute(sql, params)
    row = cursor.fetchone()
    if row is None:
        raise PersistenceError("Database operation did not return the expected row")
    return row[0]


def _upsert_source(cursor, source_name: str):
    return _one(cursor, """
        INSERT INTO job_sources (name, source_type) VALUES (%s, 'api')
        ON CONFLICT (name) DO UPDATE SET name=EXCLUDED.name RETURNING id
    """, (source_name,))


def _upsert_company(cursor, company: str, normalized_company: str):
    return _one(cursor, """
        INSERT INTO companies (name, normalized_name) VALUES (%s, %s)
        ON CONFLICT (normalized_name) DO UPDATE SET name=EXCLUDED.name
        RETURNING id
    """, (company, normalized_company))


_JOB_COLUMNS = """
 company_id, canonical_title, normalized_title, description, location_text,
 country_code, work_arrangement, remote_scope, eligible_country_codes,
 relocation_required, work_authorisation_notes, employment_type,
 experience_level, salary_min, salary_max, salary_currency, posted_at,
 expires_at, canonical_url, content_fingerprint
"""
_JOB_INSERT = "INSERT INTO jobs (" + _JOB_COLUMNS + ") VALUES (" + ",".join(["%s"] * 20) + ") RETURNING id"
_JOB_UPDATE = """
UPDATE jobs SET company_id=%s, canonical_title=%s, normalized_title=%s,
 description=%s, location_text=%s, country_code=%s, work_arrangement=%s,
 remote_scope=%s, eligible_country_codes=%s, relocation_required=%s,
 work_authorisation_notes=%s, employment_type=%s, experience_level=%s,
 salary_min=%s, salary_max=%s, salary_currency=%s, posted_at=%s,
 expires_at=%s, canonical_url=%s, content_fingerprint=%s,
 last_seen_at=now(), updated_at=now(), is_active=TRUE WHERE id=%s
"""


def _job_values(job: dict[str, Any], company_id: Any) -> tuple[Any, ...]:
    return (
        company_id, job["title"], job["normalized_title"],
        (job.get("description") or "").strip(), job.get("location_text"),
        job.get("country_code"), job["work_arrangement"], job["remote_scope"],
        job["eligible_country_codes"], job.get("relocation_required"),
        job.get("work_authorisation_notes"), job["employment_type"],
        job["experience_level"], job.get("salary_min"), job.get("salary_max"),
        job.get("salary_currency"), job.get("posted_at"), job.get("expires_at"),
        job.get("canonical_url"), job.get("content_fingerprint"),
    )


def persist_processed_batch(connection, batch: dict[str, Any]) -> dict[str, int]:
    """Persist one batch atomically and return write counters.

    The stable (source, external ID) raw-record key makes repeat runs
    idempotent. Existing links update their job. Similar cross-source
    fingerprints remain separate until a human explicitly merges them.
    """
    counts = {
        "raw_records_upserted": 0, "jobs_inserted": 0,
        "jobs_updated": 0, "records_rejected": 0,
        "review_cases_upserted": 0,
    }
    persisted_job_ids: dict[tuple[str, str], Any] = {}
    cursor = connection.cursor()
    try:
        for job in batch.get("accepted", []):
            source_id = _upsert_source(cursor, job["source_name"])
            raw_id = _one(cursor, """
                INSERT INTO raw_job_records
                    (source_id, external_id, source_url, retrieved_at, payload, processing_status)
                VALUES (%s, %s, %s, %s, %s::jsonb, 'pending')
                ON CONFLICT (source_id, external_id) DO UPDATE SET
                    source_url=EXCLUDED.source_url, retrieved_at=EXCLUDED.retrieved_at,
                    payload=EXCLUDED.payload, processing_status='pending',
                    processing_error=NULL
                RETURNING id
            """, (
                source_id, job["source_external_id"], job["source_url"],
                job["retrieved_at"], json.dumps(job.get("raw_payload") or {}),
            ))
            counts["raw_records_upserted"] += 1
            cursor.execute(
                "SELECT job_id FROM job_source_records WHERE raw_record_id=%s",
                (raw_id,),
            )
            linked = cursor.fetchone()

            if not (job.get("description") or "").strip():
                cursor.execute("""
                    UPDATE raw_job_records SET processing_status='rejected',
                    processing_error='Description is empty; canonical jobs require a description'
                    WHERE id=%s
                """, (raw_id,))
                counts["records_rejected"] += 1
                continue

            company_id = _upsert_company(
                cursor, job["company"], job["normalized_company"]
            )
            values = _job_values(job, company_id)
            if linked:
                job_id = linked[0]
                cursor.execute(_JOB_UPDATE, values + (job_id,))
                counts["jobs_updated"] += 1
            else:
                job_id = _one(cursor, _JOB_INSERT, values)
                cursor.execute("""
                    INSERT INTO job_source_records
                        (job_id, raw_record_id, source_external_id, source_url, is_primary_source)
                    VALUES (%s, %s, %s, %s, TRUE)
                    ON CONFLICT (raw_record_id) DO NOTHING
                """, (
                    job_id, raw_id, job["source_external_id"], job["source_url"],
                ))
                counts["jobs_inserted"] += 1

            persisted_job_ids[(job["source_name"].casefold(), job["source_external_id"])] = job_id

            classifier_groups: dict[tuple[str, str], set[int]] = {}
            for assignment in job.get("category_assignments", []):
                category_id = _one(
                    cursor, "SELECT id FROM job_categories WHERE code=%s",
                    (assignment["category"],),
                )
                classifier_key = (
                    assignment["classifier_name"], assignment["classifier_version"]
                )
                classifier_groups.setdefault(classifier_key, set()).add(category_id)
                cursor.execute("""
                    INSERT INTO job_category_assignments
                        (job_id, category_id, confidence, evidence, classifier_name,
                         classifier_version, review_status)
                    VALUES (%s, %s, %s, %s::jsonb, %s, %s, %s)
                    ON CONFLICT (job_id, category_id, classifier_version)
                    DO UPDATE SET confidence=EXCLUDED.confidence,
                        evidence=EXCLUDED.evidence,
                        classifier_name=EXCLUDED.classifier_name,
                        review_status=CASE
                            WHEN job_category_assignments.review_status IN ('accepted', 'rejected')
                            THEN job_category_assignments.review_status
                            ELSE EXCLUDED.review_status
                        END,
                        classified_at=now()
                """, (
                    job_id, category_id, assignment["confidence"],
                    json.dumps(assignment["evidence"]), assignment["classifier_name"],
                    assignment["classifier_version"], assignment["review_status"],
                ))

            # Refresh machine-generated assignments without erasing human decisions.
            # An empty result still clears stale, unreviewed assignments from this
            # deterministic classifier/version.
            classifier_groups.setdefault(("deterministic_phrase_rules", "1.0"), set())
            for (classifier_name, classifier_version), category_ids in classifier_groups.items():
                cursor.execute("""
                    DELETE FROM job_category_assignments
                    WHERE job_id=%s AND classifier_name=%s AND classifier_version=%s
                      AND review_status IN ('unreviewed', 'needs_review')
                      AND NOT (category_id = ANY(%s::smallint[]))
                """, (
                    job_id, classifier_name, classifier_version, sorted(category_ids)
                ))

            if "job_skills" in job:
                cursor.execute("DELETE FROM job_skills WHERE job_id=%s", (job_id,))
                for skill in job.get("job_skills", []):
                    skill_id = _one(cursor, """
                        INSERT INTO skills (name, normalized_name)
                        VALUES (%s, %s)
                        ON CONFLICT (normalized_name) DO UPDATE SET name=EXCLUDED.name
                        RETURNING id
                    """, (skill["name"], skill["normalized_name"]))
                    cursor.execute("""
                        INSERT INTO job_skills
                            (job_id, skill_id, requirement_type, evidence,
                             extraction_method, extraction_version)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        ON CONFLICT (job_id, skill_id, requirement_type, extraction_version)
                        DO UPDATE SET evidence=EXCLUDED.evidence,
                            extraction_method=EXCLUDED.extraction_method
                    """, (job_id, skill_id, skill["requirement_type"],
                          skill.get("evidence"), skill["extraction_method"],
                          skill["extraction_version"]))

            cursor.execute("""
                UPDATE raw_job_records SET processing_status='processed',
                processing_error=NULL WHERE id=%s
            """, (raw_id,))

        for review_case in batch.get("cross_source_review", []):
            matched_job_ids = []
            matched_sources = []
            for source_record in review_case.get("records", []):
                key = (
                    str(source_record.get("source_name", "")).casefold(),
                    str(source_record.get("source_external_id", "")),
                )
                job_id = persisted_job_ids.get(key)
                if job_id is not None:
                    matched_job_ids.append(job_id)
                    matched_sources.append(source_record)
            if len(set(matched_job_ids)) < 2:
                continue
            cursor.execute("""
                INSERT INTO job_duplicate_review_cases
                    (content_fingerprint, reason, matched_job_ids, matched_sources)
                VALUES (%s, %s, %s::uuid[], %s::jsonb)
                ON CONFLICT (content_fingerprint) DO UPDATE SET
                    reason=EXCLUDED.reason,
                    matched_job_ids=EXCLUDED.matched_job_ids,
                    matched_sources=EXCLUDED.matched_sources,
                    last_seen_at=now()
            """, (
                review_case["content_fingerprint"], review_case["reason"],
                list(dict.fromkeys(matched_job_ids)), json.dumps(matched_sources),
            ))
            counts["review_cases_upserted"] += 1

        connection.commit()
    except Exception as exc:
        connection.rollback()
        raise PersistenceError(f"Batch persistence failed: {exc}") from exc
    finally:
        cursor.close()
    return counts
