"""Source sync orchestration and pipeline-run monitoring.

The runner is dependency-injected at the fetch boundary so it can be tested
without external API access. The production entry point uses the Jooble
adapter; Jobicy is intentionally not enabled for public aggregation.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any, Callable

from ingestion.database import persist_processed_batch
from ingestion.jooble import fetch_jobs as fetch_jooble_jobs
from ingestion.jooble import normalise_job as normalise_jooble_job
from ingestion.pipeline import process_job_records


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _fetch_one(cursor, sql: str, params: tuple[Any, ...]):
    cursor.execute(sql, params)
    row = cursor.fetchone()
    if row is None:
        raise RuntimeError("Database did not return the expected identifier")
    return row[0]


def run_jooble_sync(
    connection,
    *,
    keywords: str,
    location: str = "South Africa",
    api_key: str | None = None,
    api_base_url: str | None = None,
    fetcher: Callable[..., dict[str, Any]] = fetch_jooble_jobs,
) -> dict[str, Any]:
    """Fetch one Jooble page, process it, persist it and record sync health.

    An API/network failure is recorded as a failed pipeline run and returned
    without marking any previously collected vacancy inactive.
    """
    api_base_url = api_base_url or os.getenv("JOOBLE_API_BASE_URL") or "https://za.jooble.org/api/"
    started_at = _utc_now()
    cursor = connection.cursor()
    try:
        source_id = _fetch_one(cursor, """
            INSERT INTO job_sources (name, source_type, base_url, last_checked_at)
            VALUES ('Jooble', 'api', %s, %s)
            ON CONFLICT (name) DO UPDATE SET
                base_url=COALESCE(EXCLUDED.base_url, job_sources.base_url),
                last_checked_at=EXCLUDED.last_checked_at
            RETURNING id
        """, (api_base_url, started_at))
        run_id = _fetch_one(cursor, """
            INSERT INTO pipeline_runs (source_id, pipeline_name, status, started_at)
            VALUES (%s, 'jooble_ingestion', 'running', %s)
            RETURNING id
        """, (source_id, started_at))
        connection.commit()
    except Exception:
        connection.rollback()
        cursor.close()
        raise
    cursor.close()

    try:
        response = fetcher(
            keywords=keywords,
            location=location,
            api_key=api_key,
            api_base_url=api_base_url,
        )
        if not isinstance(response, dict) or not isinstance(response.get("jobs", []), list):
            raise ValueError("Jooble response must be an object containing a jobs list")

        retrieved_at = _utc_now()
        raw_jobs = response.get("jobs", [])
        normalised = []
        adapter_rejected = []
        for index, raw in enumerate(raw_jobs):
            try:
                normalised.append(normalise_jooble_job(raw, retrieved_at))
            except (TypeError, ValueError) as exc:
                adapter_rejected.append({
                    "record_index": str(index),
                    "reason": str(exc),
                    "stage": "source_adapter",
                })

        processed = process_job_records(normalised)
        persisted = persist_processed_batch(connection, processed)
        rejected_total = (
            len(adapter_rejected) + processed["summary"]["records_rejected"]
            + persisted["records_rejected"]
        )
        # Cross-source fingerprint matches are review cases, not confirmed duplicates.
        duplicate_total = processed["summary"]["source_duplicates"]
        accepted_total = persisted["jobs_inserted"] + persisted["jobs_updated"]
        status = "partial" if rejected_total else "succeeded"
        finished_at = _utc_now()
        metrics = {
            "query_location": location,
            "query_keywords": keywords,
            "provider_total_count": response.get("totalCount"),
            "persistence": persisted,
            "cross_source_review_groups": processed["summary"]["cross_source_review_groups"],
            "records_persisted": accepted_total,
            "records_rejected_by_persistence": persisted["records_rejected"],
        }
        cursor = connection.cursor()
        cursor.execute("""
            UPDATE pipeline_runs SET status=%s, finished_at=%s,
                records_fetched=%s, records_accepted=%s, records_rejected=%s,
                duplicates_found=%s, metrics=%s::jsonb
            WHERE id=%s
        """, (
            status, finished_at, len(raw_jobs),
            processed["summary"]["records_accepted"], rejected_total,
            duplicate_total, json.dumps(metrics), run_id,
        ))
        cursor.execute("""
            UPDATE job_sources SET last_checked_at=%s,
                last_successful_sync_at=%s, last_error=NULL
            WHERE id=%s
        """, (finished_at, finished_at, source_id))
        connection.commit()
        cursor.close()
        return {
            "run_id": str(run_id),
            "status": status,
            "records_fetched": len(raw_jobs),
            "records_accepted": accepted_total,
            "records_rejected": rejected_total,
            "duplicates_found": duplicate_total,
            "adapter_rejected": adapter_rejected,
            "processing": processed["summary"],
            "persistence": persisted,
        }
    except Exception as exc:
        finished_at = _utc_now()
        cursor = connection.cursor()
        try:
            cursor.execute("""
                UPDATE pipeline_runs SET status='failed', finished_at=%s,
                    error_summary=%s
                WHERE id=%s
            """, (finished_at, str(exc)[:2000], run_id))
            cursor.execute("""
                UPDATE job_sources SET last_checked_at=%s, last_error=%s
                WHERE id=%s
            """, (finished_at, str(exc)[:2000], source_id))
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            cursor.close()
        return {
            "run_id": str(run_id),
            "status": "failed",
            "records_fetched": 0,
            "records_accepted": 0,
            "records_rejected": 0,
            "duplicates_found": 0,
            "error": str(exc),
        }


def main() -> int:
    """Run one South African Jooble sync from environment configuration."""
    from ingestion.database import connect_from_env

    connection = connect_from_env()
    try:
        result = run_jooble_sync(
            connection,
            keywords=os.getenv(
                "JOOBLE_KEYWORDS",
                "data analyst OR data engineer OR data scientist OR BI analyst",
            ),
            location=os.getenv("JOOBLE_LOCATION", "South Africa"),
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1 if result["status"] == "failed" else 0
    finally:
        connection.close()


if __name__ == "__main__":
    raise SystemExit(main())
