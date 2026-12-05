from __future__ import annotations

import os
import unittest
from pathlib import Path

try:
    import psycopg
except ImportError:
    psycopg = None

from ingestion.database import persist_processed_batch


DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()


def job(source="Jooble", external_id="job-1", **updates):
    value = {
        "source_name": source,
        "source_external_id": external_id,
        "source_url": f"https://{source.lower()}.example/jobs/{external_id}",
        "retrieved_at": "2026-12-05T06:00:00+00:00",
        "raw_payload": {"id": external_id, "source": source},
        "title": "Data Analyst",
        "normalized_title": "data_analyst",
        "company": "Example Ltd",
        "normalized_company": "example_ltd",
        "description": "Analyse datasets and investigate trends.",
        "location_text": "Cape Town, South Africa",
        "country_code": "ZA",
        "work_arrangement": "unspecified",
        "remote_scope": "unspecified",
        "eligible_country_codes": [],
        "relocation_required": None,
        "work_authorisation_notes": None,
        "employment_type": "permanent",
        "experience_level": "junior",
        "salary_min": None,
        "salary_max": None,
        "salary_currency": None,
        "posted_at": "2026-12-01T00:00:00+00:00",
        "expires_at": None,
        "canonical_url": f"https://{source.lower()}.example/jobs/{external_id}",
        "content_fingerprint": "shared-fingerprint",
        "category_assignments": [{
            "category": "analytics",
            "confidence": 0.8,
            "evidence": {"responsibilities": ["analyse datasets"]},
            "classifier_name": "deterministic_phrase_rules",
            "classifier_version": "1.0",
            "review_status": "unreviewed",
        }],
    }
    value.update(updates)
    return value


@unittest.skipUnless(DATABASE_URL and psycopg, "PostgreSQL integration environment not configured")
class PostgreSQLPersistenceIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.connection = psycopg.connect(DATABASE_URL)
        schema = Path(__file__).resolve().parents[1] / "database" / "schema.sql"
        with cls.connection.cursor() as cursor:
            cursor.execute(schema.read_text(encoding="utf-8"), prepare=False)
        cls.connection.commit()

    @classmethod
    def tearDownClass(cls):
        cls.connection.close()

    def setUp(self):
        with self.connection.cursor() as cursor:
            cursor.execute("""
                TRUNCATE job_source_records, job_category_assignments,
                    raw_job_records, jobs, companies, job_sources
                RESTART IDENTITY CASCADE
            """)
        self.connection.commit()

    def _count(self, table):
        with self.connection.cursor() as cursor:
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            return cursor.fetchone()[0]

    def test_persists_raw_job_link_and_category_to_real_postgres(self):
        result = persist_processed_batch(self.connection, {"accepted": [job()]})
        self.assertEqual(result["jobs_inserted"], 1)
        self.assertEqual(self._count("raw_job_records"), 1)
        self.assertEqual(self._count("jobs"), 1)
        self.assertEqual(self._count("job_source_records"), 1)
        self.assertEqual(self._count("job_category_assignments"), 1)

    def test_repeated_source_identifier_updates_same_job(self):
        persist_processed_batch(self.connection, {"accepted": [job()]})
        result = persist_processed_batch(
            self.connection,
            {"accepted": [job(retrieved_at="2026-12-05T07:00:00+00:00")]},
        )
        self.assertEqual(result["jobs_updated"], 1)
        self.assertEqual(self._count("raw_job_records"), 1)
        self.assertEqual(self._count("jobs"), 1)
        self.assertEqual(self._count("job_source_records"), 1)

    def test_cross_source_fingerprint_matches_are_not_merged(self):
        result = persist_processed_batch(self.connection, {
            "accepted": [
                job(source="Jooble", external_id="j-1"),
                job(source="OtherFeed", external_id="o-1"),
            ]
        })
        self.assertEqual(result["jobs_inserted"], 2)
        self.assertEqual(self._count("jobs"), 2)
        self.assertEqual(self._count("raw_job_records"), 2)

    def test_database_failure_rolls_back_all_records(self):
        bad = job(category_assignments=[{
            "category": "not-a-real-category", "confidence": 0.8,
            "evidence": {}, "classifier_name": "test",
            "classifier_version": "1", "review_status": "unreviewed",
        }])
        with self.assertRaises(Exception):
            persist_processed_batch(self.connection, {"accepted": [bad]})
        self.assertEqual(self._count("raw_job_records"), 0)
        self.assertEqual(self._count("jobs"), 0)
        self.assertEqual(self._count("companies"), 0)


if __name__ == "__main__":
    unittest.main()
