import json
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from ingestion.jooble import JoobleError, fetch_jobs, normalise_job


class JoobleAdapterTests(unittest.TestCase):
    def test_missing_api_key_fails_clearly(self):
        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaisesRegex(JoobleError, "JOOBLE_API_KEY"):
                fetch_jobs("data analyst", "South Africa")

    def test_request_uses_country_api_url_and_json_body(self):
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self): return b'{"jobs": [], "totalCount": 0}'

        with patch("ingestion.jooble.urlopen", return_value=Response()) as mocked:
            result = fetch_jobs(
                "data analyst", "South Africa", api_key="test-key",
                api_base_url="https://za.jooble.org/api/",
            )
        request = mocked.call_args.args[0]
        self.assertEqual(request.full_url, "https://za.jooble.org/api/test-key")
        self.assertEqual(json.loads(request.data)["location"], "South Africa")
        self.assertEqual(result["jobs"], [])

    def test_normalise_preserves_sa_location_and_original_link(self):
        result = normalise_job(
            {"id": "abc", "title": "Junior Data Analyst", "company": "Example",
             "location": "Johannesburg, Gauteng", "snippet": "Analyse reports.",
             "link": "https://example.org/job/abc", "updated": "2026-12-04"},
            datetime(2026, 12, 4, tzinfo=timezone.utc),
        )
        self.assertEqual(result["location_text"], "Johannesburg, Gauteng")
        self.assertEqual(result["source_url"], "https://example.org/job/abc")
        self.assertEqual(result["source_name"], "Jooble")

    def test_invalid_record_is_rejected(self):
        with self.assertRaises(ValueError):
            normalise_job({"company": "Example"})


if __name__ == "__main__":
    unittest.main()
