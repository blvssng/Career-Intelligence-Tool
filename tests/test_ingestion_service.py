from __future__ import annotations

import unittest
from unittest.mock import patch

from ingestion.service import ingest_records


def sample_record(external_id="job-1", **updates):
    record = {
        "source_name": "Jooble", "source_external_id": external_id,
        "title": "Data Analyst", "company": "Example Ltd",
        "description": "Analyse datasets and investigate trends.",
        "location_text": "Johannesburg, South Africa",
        "work_arrangement": "unspecified", "remote_scope": "unspecified",
        "eligible_country_codes": [], "employment_type": "full-time",
        "experience_level": "junior",
        "source_url": f"https://jobs.example/{external_id}",
        "retrieved_at": "2026-12-05T06:00:00+00:00",
        "posted_at": "2026-12-01", "raw_payload": {"id": external_id},
    }
    record.update(updates)
    return record


class IngestionServiceTests(unittest.TestCase):
    @patch("ingestion.service.persist_processed_batch")
    def test_processes_then_persists_accepted_records(self, persist):
        persist.return_value = {
            "raw_records_upserted": 1, "jobs_inserted": 1,
            "jobs_updated": 0, "records_rejected": 0,
        }
        result = ingest_records(object(), [sample_record()])
        self.assertEqual(result["processing"]["records_accepted"], 1)
        self.assertEqual(result["persistence"]["jobs_inserted"], 1)
        self.assertEqual(persist.call_count, 1)
        batch = persist.call_args.args[1]
        self.assertEqual(batch["accepted"][0]["source_name"], "Jooble")

    @patch("ingestion.service.persist_processed_batch")
    def test_invalid_source_record_is_reported_and_not_persisted_as_job(self, persist):
        persist.return_value = {
            "raw_records_upserted": 0, "jobs_inserted": 0,
            "jobs_updated": 0, "records_rejected": 0,
        }
        result = ingest_records(object(), [sample_record(source_url="not-a-url")])
        self.assertEqual(result["processing"]["records_rejected"], 1)
        self.assertEqual(persist.call_args.args[1]["accepted"], [])
        self.assertEqual(len(result["rejected_records"]), 1)


if __name__ == "__main__":
    unittest.main()
