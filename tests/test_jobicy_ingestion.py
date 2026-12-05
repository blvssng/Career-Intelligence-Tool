import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from ingestion.jobicy import fetch_jobs, normalise_job


class JobicyNormalisationTests(unittest.TestCase):
    def test_country_specific_jobicy_geo_is_not_mislabelled_as_region(self):
        result = normalise_job({
            "id": 3, "jobTitle": "Data Analyst", "companyName": "Example",
            "jobDescription": "Analyse datasets.", "jobGeo": "Canada",
            "url": "https://example.com/3",
        })
        self.assertEqual(result["work_arrangement"], "remote")
        self.assertEqual(result["remote_scope"], "country")
        self.assertEqual(result["eligible_country_codes"], ["CA"])

    def test_unknown_jobicy_geo_remains_unspecified(self):
        result = normalise_job({
            "id": 4, "jobTitle": "Data Analyst", "companyName": "Example",
            "jobDescription": "Analyse datasets.", "jobGeo": "Remote - flexible",
            "url": "https://example.com/4",
        })
        self.assertEqual(result["work_arrangement"], "remote")
        self.assertEqual(result["remote_scope"], "unspecified")
        self.assertEqual(result["eligible_country_codes"], [])

    def test_worldwide_remote_role_is_marked_worldwide(self):
        job = {
            "id": 123, "jobTitle": "Data Analyst", "companyName": "Example",
            "jobDescription": "Analyse data and report insights.",
            "jobGeo": "Anywhere", "url": "https://jobicy.com/jobs/example",
        }
        result = normalise_job(job, datetime(2026, 12, 4, tzinfo=timezone.utc))
        self.assertEqual(result["remote_scope"], "worldwide")
        self.assertEqual(result["work_arrangement"], "remote")
        self.assertEqual(result["source_name"], "Jobicy")
        self.assertIn("jobicy.com", result["source_url"])

    def test_restricted_remote_location_is_not_assumed_global(self):
        job = {
            "id": 124, "jobTitle": "BI Analyst", "companyName": "Example",
            "jobDescription": "Build dashboards.", "jobGeo": "USA",
            "url": "https://jobicy.com/jobs/usa-role",
        }
        result = normalise_job(job)
        self.assertEqual(result["remote_scope"], "country")
        self.assertEqual(result["eligible_country_codes"], ["US"])

    def test_missing_required_fields_are_rejected(self):
        with self.assertRaises(ValueError):
            normalise_job({"id": 1, "jobTitle": "Analyst"})

    def test_fetch_jobs_deduplicates_ids_and_uses_cursor(self):
        pages = [
            {"success": True, "jobs": [{"id": 1}, {"id": 2}], "nextCursor": "next", "hasMore": True},
            {"success": True, "jobs": [{"id": 2}, {"id": 3}], "nextCursor": None, "hasMore": False},
        ]
        with patch("ingestion.jobicy._request_json", side_effect=pages) as request, patch("ingestion.jobicy.time.sleep"):
            found = fetch_jobs(count=10, max_pages=2, pause_seconds=0)
        self.assertEqual([job["id"] for job in found], [1, 2, 3])
        self.assertEqual(request.call_count, 2)
        self.assertIn("cursor=next", request.call_args_list[1].args[0])

    def test_invalid_page_size_is_rejected(self):
        with self.assertRaises(ValueError):
            fetch_jobs(count=101)


if __name__ == "__main__":
    unittest.main()
