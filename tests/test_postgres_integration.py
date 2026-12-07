from __future__ import annotations

import os
import unittest
from pathlib import Path

try:
    import psycopg
except ImportError:
    psycopg = None

from ingestion.database import persist_processed_batch
from ingestion.runner import run_jooble_sync
from dashboard_data import fetch_dashboard_metrics, fetch_jobs, fetch_source_health, fetch_market_insights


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
                TRUNCATE job_duplicate_review_cases, job_source_records, job_category_assignments,
                    job_skills, raw_job_records, jobs, companies, job_sources, skills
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

    def test_cross_source_review_case_is_persisted_idempotently(self):
        batch = {
            "accepted": [
                job(source="Jooble", external_id="j-review"),
                job(source="OtherFeed", external_id="o-review"),
            ],
            "cross_source_review": [{
                "content_fingerprint": "review-fingerprint",
                "reason": "Matching company, title and location; review required.",
                "records": [
                    {"source_name": "Jooble", "source_external_id": "j-review", "source_url": "https://jooble.example/j-review"},
                    {"source_name": "OtherFeed", "source_external_id": "o-review", "source_url": "https://otherfeed.example/o-review"},
                ],
            }],
        }
        first = persist_processed_batch(self.connection, batch)
        second = persist_processed_batch(self.connection, batch)
        self.assertEqual(first["review_cases_upserted"], 1)
        self.assertEqual(second["review_cases_upserted"], 1)
        self.assertEqual(self._count("job_duplicate_review_cases"), 1)
        with self.connection.cursor() as cursor:
            cursor.execute("SELECT status, cardinality(matched_job_ids) FROM job_duplicate_review_cases")
            status, matched_count = cursor.fetchone()
        self.assertEqual(status, "open")
        self.assertEqual(matched_count, 2)
        self.assertEqual(self._count("jobs"), 2)

    def test_source_update_removes_stale_unreviewed_category_assignments(self):
        persist_processed_batch(self.connection, {"accepted": [job()]})
        self.assertEqual(self._count("job_category_assignments"), 1)

        persist_processed_batch(
            self.connection,
            {"accepted": [job(category_assignments=[])]},
        )
        self.assertEqual(self._count("job_category_assignments"), 0)

    def test_source_update_preserves_human_reviewed_category_assignments(self):
        persist_processed_batch(self.connection, {"accepted": [job()]})
        with self.connection.cursor() as cursor:
            cursor.execute(
                "UPDATE job_category_assignments SET review_status='accepted'"
            )
        self.connection.commit()

        engineering = {
            "category": "engineering",
            "confidence": 0.75,
            "evidence": {"responsibilities": ["build data pipelines"]},
            "classifier_name": "deterministic_phrase_rules",
            "classifier_version": "1.0",
            "review_status": "unreviewed",
        }
        persist_processed_batch(
            self.connection,
            {"accepted": [job(category_assignments=[engineering])]},
        )
        with self.connection.cursor() as cursor:
            cursor.execute("""
                SELECT cat.code, assignment.review_status
                FROM job_category_assignments assignment
                JOIN job_categories cat ON cat.id=assignment.category_id
                ORDER BY cat.code
            """)
            assignments = dict(cursor.fetchall())
        self.assertEqual(assignments, {
            "analytics": "accepted",
            "engineering": "unreviewed",
        })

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


    def test_jooble_runner_records_partial_sync_and_rejected_source_row(self):
        def fake_fetcher(**kwargs):
            return {
                "totalCount": 2,
                "jobs": [
                    {
                        "id": "j-100", "title": "Data Analyst",
                        "company": "Example Ltd", "link": "https://jobs.example/j-100",
                        "location": "Cape Town", "snippet": "Analyse datasets and investigate trends.",
                        "updated": "2026-12-01",
                    },
                    {"id": "bad-row", "company": "No title", "link": "https://jobs.example/bad"},
                ],
            }

        result = run_jooble_sync(
            self.connection, keywords="data analyst", location="South Africa",
            api_key="test-key", fetcher=fake_fetcher,
        )
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["records_fetched"], 2)
        self.assertEqual(result["records_accepted"], 1)
        self.assertEqual(result["records_rejected"], 1)
        self.assertEqual(self._count("jobs"), 1)
        self.assertEqual(self._count("pipeline_runs"), 1)
        with self.connection.cursor() as cursor:
            cursor.execute("SELECT status FROM pipeline_runs")
            self.assertEqual(cursor.fetchone()[0], "partial")
            cursor.execute("SELECT last_successful_sync_at, last_error FROM job_sources WHERE name='Jooble'")
            last_success, last_error = cursor.fetchone()
            self.assertIsNotNone(last_success)
            self.assertIsNone(last_error)

    def test_runner_fetches_multiple_pages_until_total_is_reached(self):
        calls = []
        def fake_fetcher(**kwargs):
            calls.append(kwargs["page"])
            if kwargs["page"] == 1:
                return {"totalCount": 3, "jobs": [
                    {"id": "page-1a", "title": "Data Analyst", "company": "A", "link": "https://jobs.example/1a", "location": "Johannesburg", "snippet": "Analyse datasets."},
                    {"id": "page-1b", "title": "Data Engineer", "company": "B", "link": "https://jobs.example/1b", "location": "Cape Town", "snippet": "Build data pipelines."},
                ]}
            return {"totalCount": 3, "jobs": [
                {"id": "page-2a", "title": "BI Analyst", "company": "C", "link": "https://jobs.example/2a", "location": "Durban", "snippet": "Build BI reports."},
            ]}
        result = run_jooble_sync(
            self.connection, keywords="data", location="South Africa",
            api_key="test-key", fetcher=fake_fetcher, results_per_page=2,
        )
        self.assertEqual(calls, [1, 2])
        self.assertEqual(result["pages_fetched"], 2)
        self.assertEqual(result["records_fetched"], 3)
        self.assertEqual(result["records_accepted"], 3)
        self.assertEqual(self._count("jobs"), 3)

    def test_runner_stops_at_configured_page_limit(self):
        calls = []
        def fake_fetcher(**kwargs):
            calls.append(kwargs["page"])
            return {"totalCount": 1000, "jobs": [
                {"id": "job-" + str(kwargs["page"]) + "-" + str(i),
                 "title": "Data Analyst", "company": "Company " + str(i),
                 "link": "https://jobs.example/" + str(kwargs["page"]) + "-" + str(i),
                 "location": "South Africa", "snippet": "Analyse datasets."}
                for i in range(kwargs["results_per_page"])
            ]}
        result = run_jooble_sync(
            self.connection, keywords="data", location="South Africa",
            api_key="test-key", fetcher=fake_fetcher, max_pages=2, results_per_page=2,
        )
        self.assertEqual(calls, [1, 2])
        self.assertEqual(result["pages_fetched"], 2)
        self.assertEqual(result["records_fetched"], 4)

    def test_runner_acceptance_metric_counts_only_persisted_jobs(self):
        def fake_fetcher(**kwargs):
            return {
                "totalCount": 1,
                "jobs": [{
                    "id": "empty-description",
                    "title": "Data Analyst",
                    "company": "Example Ltd",
                    "link": "https://jobs.example/empty-description",
                    "location": "Johannesburg",
                    "snippet": "",
                    "updated": "2026-12-01",
                }],
            }

        result = run_jooble_sync(
            self.connection, keywords="data analyst", location="South Africa",
            api_key="test-key", fetcher=fake_fetcher,
        )
        self.assertEqual(result["processing"]["records_accepted"], 1)
        self.assertEqual(result["persistence"]["records_rejected"], 1)
        self.assertEqual(result["records_accepted"], 0)
        self.assertEqual(result["records_rejected"], 1)
        with self.connection.cursor() as cursor:
            cursor.execute("SELECT records_accepted, records_rejected FROM pipeline_runs")
            accepted, rejected = cursor.fetchone()
        self.assertEqual(accepted, 0)
        self.assertEqual(rejected, 1)
        self.assertEqual(self._count("jobs"), 0)

    def test_jooble_fetch_failure_is_recorded_without_deactivating_existing_jobs(self):
        persist_processed_batch(self.connection, {"accepted": [job()]})

        def failed_fetcher(**kwargs):
            raise RuntimeError("simulated upstream timeout")

        result = run_jooble_sync(
            self.connection, keywords="data analyst", location="South Africa",
            api_key="test-key", fetcher=failed_fetcher,
        )
        self.assertEqual(result["status"], "failed")
        self.assertIn("timeout", result["error"])
        self.assertEqual(self._count("jobs"), 1)
        with self.connection.cursor() as cursor:
            cursor.execute("SELECT is_active FROM jobs")
            self.assertTrue(cursor.fetchone()[0])
            cursor.execute("SELECT status, error_summary FROM pipeline_runs")
            status, error = cursor.fetchone()
            self.assertEqual(status, "failed")
            self.assertIn("timeout", error)
            cursor.execute("SELECT last_error FROM job_sources WHERE name='Jooble'")
            self.assertIn("timeout", cursor.fetchone()[0])


    def test_dashboard_queries_read_persisted_jobs_and_source_health(self):
        persist_processed_batch(self.connection, {"accepted": [job()]})
        jobs = fetch_jobs(self.connection, category="analytics", country_code="ZA")
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["title"], "Data Analyst")
        self.assertEqual(jobs[0]["country_code"], "ZA")
        self.assertEqual(jobs[0]["category_assignments"][0]["category"], "analytics")
        self.assertEqual(jobs[0]["sources"][0]["name"], "Jooble")

        metrics = fetch_dashboard_metrics(self.connection)
        self.assertEqual(metrics["active_jobs"], 1)
        self.assertEqual(metrics["south_africa_jobs"], 1)

        sources = fetch_source_health(self.connection)
        self.assertEqual([item["name"] for item in sources], ["Jooble"])


    def test_market_insights_aggregate_real_postgres_records(self):
        persist_processed_batch(self.connection, {"accepted": [job()]})
        with self.connection.cursor() as cursor:
            cursor.execute("INSERT INTO skills (name, normalized_name) VALUES ('SQL', 'sql') RETURNING id")
            skill_id = cursor.fetchone()[0]
            cursor.execute("INSERT INTO job_skills (job_id, skill_id, requirement_type, extraction_method, extraction_version) SELECT id, %s, 'required', 'test', '1' FROM jobs", (skill_id,))
        self.connection.commit()
        insights = fetch_market_insights(self.connection)
        self.assertEqual(insights["categories"][0]["label"], "analytics")
        self.assertEqual(insights["countries"][0]["label"], "ZA")
        self.assertEqual(insights["skills"][0]["label"], "SQL")
        self.assertEqual(insights["experience"][0]["label"], "junior")
        self.assertTrue(insights["weekly_postings"])


    def test_persists_and_replaces_job_skill_evidence_on_source_update(self):
        first = job(job_skills=[{
            "name": "Python", "normalized_name": "python",
            "requirement_type": "required", "evidence": "Python is required.",
            "extraction_method": "test", "extraction_version": "1.0",
        }])
        persist_processed_batch(self.connection, {"accepted": [first]})
        self.assertEqual(self._count("job_skills"), 1)

        second = job(job_skills=[{
            "name": "SQL", "normalized_name": "sql",
            "requirement_type": "preferred", "evidence": "SQL is preferred.",
            "extraction_method": "test", "extraction_version": "1.0",
        }])
        persist_processed_batch(self.connection, {"accepted": [second]})
        self.assertEqual(self._count("job_skills"), 1)
        stored = fetch_jobs(self.connection)
        self.assertEqual(stored[0]["job_skills"][0]["name"], "SQL")
        self.assertEqual(stored[0]["job_skills"][0]["requirement_type"], "preferred")


    def test_dashboard_shows_mentioned_skills_without_using_them_as_requirements(self):
        persist_processed_batch(self.connection, {"accepted": [job(job_skills=[
            {"name": "Python", "normalized_name": "python", "requirement_type": "mentioned",
             "evidence": "Python is used.", "extraction_method": "test", "extraction_version": "1.0"},
            {"name": "SQL", "normalized_name": "sql", "requirement_type": "required",
             "evidence": "SQL is required.", "extraction_method": "test", "extraction_version": "1.0"},
        ])]})
        vacancy = fetch_jobs(self.connection)[0]
        skill_types = {item["name"]: item["requirement_type"] for item in vacancy["job_skills"]}
        self.assertEqual(skill_types, {"Python": "mentioned", "SQL": "required"})


if __name__ == "__main__":
    unittest.main()
