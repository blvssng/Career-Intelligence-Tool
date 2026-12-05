from __future__ import annotations

import unittest
from datetime import datetime, timezone

from ingestion.canonical import JobRecordError, normalise_job_record


def sample_record(**updates):
    record = {
        "source_name": "Jooble",
        "source_external_id": "job-123",
        "title": "Junior Data Analyst",
        "company": "Example Ltd",
        "description": "Analyse operational datasets.",
        "location_text": "Cape Town, South Africa",
        "work_arrangement": "unspecified",
        "remote_scope": "unspecified",
        "eligible_country_codes": [],
        "employment_type": "full-time",
        "experience_level": "entry-level",
        "salary_min": None,
        "salary_max": None,
        "salary_currency": None,
        "posted_at": "2026-12-01",
        "expires_at": None,
        "source_url": "https://jobs.example.com/role/123?utm_source=feed#details",
        "retrieved_at": datetime(2026, 12, 5, tzinfo=timezone.utc).isoformat(),
        "attribution": "Source: Jooble",
        "raw_payload": {"id": "job-123"},
    }
    record.update(updates)
    return record


class CanonicalIngestionTests(unittest.TestCase):
    def test_normalises_source_fields_and_employment_alias(self):
        result = normalise_job_record(sample_record())
        self.assertEqual(result["normalized_title"], "junior_data_analyst")
        self.assertEqual(result["normalized_company"], "example_ltd")
        self.assertEqual(result["employment_type"], "permanent")
        self.assertEqual(result["experience_level"], "entry")
        self.assertEqual(result["country_code"], None)
        self.assertEqual(result["source_url"], "https://jobs.example.com/role/123?utm_source=feed")

    def test_preserves_explicit_remote_eligibility(self):
        result = normalise_job_record(sample_record(
            work_arrangement="remote",
            remote_scope="listed_countries",
            eligible_country_codes=["za", "GB"],
        ))
        self.assertEqual(result["work_arrangement"], "remote")
        self.assertEqual(result["remote_scope"], "listed_countries")
        self.assertEqual(result["eligible_country_codes"], ["GB", "ZA"])

    def test_does_not_infer_remote_from_location_or_description(self):
        result = normalise_job_record(sample_record(location_text="Remote - South Africa"))
        self.assertEqual(result["work_arrangement"], "unspecified")
        self.assertEqual(result["remote_scope"], "unspecified")
        self.assertIsNone(result["country_code"])

    def test_maps_jobicy_employment_list(self):
        result = normalise_job_record(sample_record(employment_type=["full-time", "contract"]))
        self.assertEqual(result["employment_type"], "unspecified")

    def test_unknown_employment_and_experience_are_safe(self):
        result = normalise_job_record(sample_record(
            employment_type=["unrecognised"], experience_level="staff-plus",
        ))
        self.assertEqual(result["employment_type"], "unspecified")
        self.assertEqual(result["experience_level"], "unspecified")

    def test_fingerprint_is_stable_and_flagged_for_review(self):
        first = normalise_job_record(sample_record())
        second = normalise_job_record(sample_record(source_name="Jobicy", source_external_id="other"))
        self.assertEqual(first["content_fingerprint"], second["content_fingerprint"])
        self.assertTrue(first["fingerprint_review_required"])

    def test_fingerprint_not_created_without_location(self):
        result = normalise_job_record(sample_record(location_text=""))
        self.assertIsNone(result["content_fingerprint"])
        self.assertFalse(result["fingerprint_review_required"])

    def test_rejects_missing_required_fields(self):
        for field in ("source_name", "source_external_id", "title", "company"):
            record = sample_record(**{field: ""})
            with self.subTest(field=field), self.assertRaises(JobRecordError):
                normalise_job_record(record)

    def test_rejects_non_http_source_url(self):
        with self.assertRaisesRegex(JobRecordError, "HTTP"):
            normalise_job_record(sample_record(source_url="javascript:alert(1)"))

    def test_rejects_non_boolean_relocation_flag(self):
        with self.assertRaisesRegex(JobRecordError, "true, false or null"):
            normalise_job_record(sample_record(relocation_required="maybe"))

    def test_rejects_bad_country_code(self):
        with self.assertRaisesRegex(JobRecordError, "two-letter"):
            normalise_job_record(sample_record(country_code="ZAF"))

    def test_rejects_bad_eligible_country_codes(self):
        with self.assertRaisesRegex(JobRecordError, "two-letter"):
            normalise_job_record(sample_record(eligible_country_codes=["South Africa"]))

    def test_rejects_invalid_date_and_date_order(self):
        with self.assertRaisesRegex(JobRecordError, "ISO"):
            normalise_job_record(sample_record(posted_at="yesterday"))
        with self.assertRaisesRegex(JobRecordError, "earlier"):
            normalise_job_record(sample_record(posted_at="2026-12-10", expires_at="2026-12-01"))

    def test_rejects_invalid_salary(self):
        with self.assertRaisesRegex(JobRecordError, "numeric"):
            normalise_job_record(sample_record(salary_min="negotiable"))
        with self.assertRaisesRegex(JobRecordError, "negative"):
            normalise_job_record(sample_record(salary_min=-1))
        with self.assertRaisesRegex(JobRecordError, "lower"):
            normalise_job_record(sample_record(salary_min=100, salary_max=50))


if __name__ == "__main__":
    unittest.main()
