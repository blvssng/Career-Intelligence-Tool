from __future__ import annotations

import os
import unittest
from unittest.mock import Mock, patch

from ingestion.database import PersistenceError, connect_from_env, persist_processed_batch


class FakeCursor:
    def __init__(self, connection):
        self.connection = connection
        self.row = None
        self.closed = False
        self.inserted_jobs = 0

    def execute(self, sql, params=()):
        compact = " ".join(sql.split())
        self.connection.calls.append((compact, params))
        if "INSERT INTO job_sources" in compact:
            self.row = ("source-id",)
        elif "INSERT INTO raw_job_records" in compact:
            self.row = ("raw-id",)
        elif "INSERT INTO companies" in compact:
            self.row = ("company-id",)
        elif "INSERT INTO jobs" in compact:
            self.inserted_jobs += 1
            self.row = (f"job-id-{self.inserted_jobs}",)
        elif "SELECT id FROM job_categories" in compact:
            self.row = (1,)
        elif "SELECT job_id FROM job_source_records" in compact:
            self.row = self.connection.existing_link
        else:
            self.row = None

    def fetchone(self):
        result, self.row = self.row, None
        return result

    def close(self):
        self.closed = True


class FakeConnection:
    def __init__(self, existing_link=None, fail_on=None):
        self.calls = []
        self.existing_link = existing_link
        self.fail_on = fail_on
        self.commits = 0
        self.rollbacks = 0
        self.cursor_instance = None

    def cursor(self):
        self.cursor_instance = FakeCursor(self)
        original = self.cursor_instance.execute

        def execute(sql, params=()):
            if self.fail_on and self.fail_on in sql:
                raise RuntimeError("simulated database failure")
            return original(sql, params)

        self.cursor_instance.execute = execute
        return self.cursor_instance

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1


def valid_job(**updates):
    job = {
        "source_name": "Jooble", "source_external_id": "abc-123",
        "source_url": "https://jobs.example/abc-123",
        "retrieved_at": "2026-12-05T06:00:00+00:00",
        "raw_payload": {"id": "abc-123"}, "title": "Data Analyst",
        "normalized_title": "data_analyst", "company": "Example Ltd",
        "normalized_company": "example_ltd",
        "description": "Analyse datasets and investigate trends.",
        "location_text": "Cape Town, South Africa", "country_code": "ZA",
        "work_arrangement": "unspecified", "remote_scope": "unspecified",
        "eligible_country_codes": [], "relocation_required": None,
        "work_authorisation_notes": None, "employment_type": "permanent",
        "experience_level": "junior", "salary_min": None, "salary_max": None,
        "salary_currency": None, "posted_at": "2026-12-01", "expires_at": None,
        "canonical_url": "https://jobs.example/abc-123",
        "content_fingerprint": "fingerprint-1",
        "category_assignments": [{
            "category": "analytics", "confidence": 0.8,
            "evidence": {"responsibilities": ["analyse datasets"]},
            "classifier_name": "deterministic_phrase_rules",
            "classifier_version": "1.0", "review_status": "unreviewed",
        }],
    }
    job.update(updates)
    return job


class DatabasePersistenceTests(unittest.TestCase):
    def test_inserts_raw_job_link_and_category_in_one_transaction(self):
        conn = FakeConnection()
        result = persist_processed_batch(conn, {"accepted": [valid_job()]})
        sql = [item[0] for item in conn.calls]
        self.assertEqual(result["jobs_inserted"], 1)
        self.assertEqual(result["raw_records_upserted"], 1)
        self.assertTrue(any("INSERT INTO job_source_records" in item for item in sql))
        self.assertTrue(any("INSERT INTO job_category_assignments" in item for item in sql))
        self.assertEqual(conn.commits, 1)
        self.assertEqual(conn.rollbacks, 0)
        self.assertTrue(conn.cursor_instance.closed)

    def test_existing_source_link_updates_job_without_duplicate_insert(self):
        conn = FakeConnection(existing_link=("existing-job-id",))
        result = persist_processed_batch(conn, {"accepted": [valid_job()]})
        sql = [item[0] for item in conn.calls]
        self.assertEqual(result["jobs_updated"], 1)
        self.assertEqual(result["jobs_inserted"], 0)
        self.assertTrue(any(item.startswith("UPDATE jobs SET") for item in sql))
        self.assertFalse(any(item.startswith("INSERT INTO jobs") for item in sql))

    def test_classifier_refresh_cleans_stale_rows_and_preserves_human_reviews(self):
        conn = FakeConnection(existing_link=("existing-job-id",))
        persist_processed_batch(conn, {"accepted": [valid_job(category_assignments=[])]})
        sql = [item[0] for item in conn.calls]
        self.assertTrue(any("DELETE FROM job_category_assignments" in item for item in sql))
        upsert = next(item for item in sql if "INSERT INTO job_category_assignments" in item)
        self.assertIn("WHEN job_category_assignments.review_status IN ('accepted', 'rejected')", upsert)

    def test_empty_description_is_kept_as_rejected_raw_record(self):
        conn = FakeConnection()
        result = persist_processed_batch(conn, {"accepted": [valid_job(description=" ")]})
        sql = [item[0] for item in conn.calls]
        self.assertEqual(result["records_rejected"], 1)
        self.assertTrue(any("processing_status='rejected'" in item for item in sql))
        self.assertEqual(conn.commits, 1)

    def test_persists_cross_source_review_case_without_merging_jobs(self):
        conn = FakeConnection()
        batch = {
            "accepted": [
                valid_job(source_name="Jooble", source_external_id="j-1"),
                valid_job(source_name="OtherFeed", source_external_id="o-1"),
            ],
            "cross_source_review": [{
                "content_fingerprint": "fingerprint-1",
                "reason": "Matching company, title and location; review required.",
                "records": [
                    {"source_name": "Jooble", "source_external_id": "j-1", "source_url": "https://jooble.example/j-1"},
                    {"source_name": "OtherFeed", "source_external_id": "o-1", "source_url": "https://other.example/o-1"},
                ],
            }],
        }
        result = persist_processed_batch(conn, batch)
        sql = [item[0] for item in conn.calls]
        self.assertEqual(result["review_cases_upserted"], 1)
        self.assertTrue(any("INSERT INTO job_duplicate_review_cases" in item for item in sql))
        self.assertEqual(result["jobs_inserted"], 2)

    def test_database_error_rolls_back_entire_batch(self):
        conn = FakeConnection(fail_on="INSERT INTO jobs")
        with self.assertRaisesRegex(PersistenceError, "Batch persistence failed"):
            persist_processed_batch(conn, {"accepted": [valid_job()]})
        self.assertEqual(conn.commits, 0)
        self.assertEqual(conn.rollbacks, 1)
        self.assertTrue(conn.cursor_instance.closed)

    def test_explicit_database_url_connects_without_environment_variable(self):
        driver = Mock()
        connection = object()
        driver.connect.return_value = connection
        with patch.dict(os.environ, {}, clear=True), patch.dict("sys.modules", {"psycopg": driver}):
            self.assertIs(connect_from_env("postgresql://example/db"), connection)
        driver.connect.assert_called_once_with("postgresql://example/db")

    def test_missing_database_url_fails_before_driver_import(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(PersistenceError, "DATABASE_URL"):
                connect_from_env()


if __name__ == "__main__":
    unittest.main()
