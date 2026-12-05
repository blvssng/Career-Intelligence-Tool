from __future__ import annotations

import unittest
from datetime import datetime, timezone

from ingestion.pipeline import process_job_records
from ingestion.jooble import normalise_job as normalise_jooble_job
from ingestion.jobicy import normalise_job as normalise_jobicy_job


def record(source="Jooble", external_id="1", **updates):
    item = {
        "source_name": source,
        "source_external_id": external_id,
        "title": "Data Analyst",
        "company": "Example Ltd",
        "description": "Analyse datasets and investigate trends.",
        "location_text": "Cape Town, South Africa",
        "work_arrangement": "unspecified",
        "remote_scope": "unspecified",
        "eligible_country_codes": [],
        "employment_type": "full-time",
        "experience_level": "junior",
        "source_url": f"https://{source.lower()}.example/jobs/{external_id}",
        "retrieved_at": datetime(2026, 12, 5, tzinfo=timezone.utc).isoformat(),
        "posted_at": "2026-12-01",
        "raw_payload": {"id": external_id},
    }
    item.update(updates)
    return item


class IngestionPipelineTests(unittest.TestCase):
    def test_accepts_and_classifies_valid_job(self):
        result = process_job_records([record()])
        self.assertEqual(result["summary"]["records_accepted"], 1)
        self.assertEqual(result["accepted"][0]["category_assignments"][0]["category"], "analytics")

    def test_extracts_skill_mentions_without_promoting_them_to_requirements(self):
        result = process_job_records([record(description="The team uses Python, SQL and Power BI.")])
        skills = {item["name"]: item["requirement_type"] for item in result["accepted"][0]["job_skills"]}
        self.assertEqual(skills, {"Power BI": "mentioned", "Python": "mentioned", "SQL": "mentioned"})

    def test_extracts_explicit_required_and_preferred_skill_evidence(self):
        result = process_job_records([record(description="Required skills: Python and SQL. Power BI is nice to have.")])
        skills = {item["name"]: item["requirement_type"] for item in result["accepted"][0]["job_skills"]}
        self.assertEqual(skills, {"Power BI": "preferred", "Python": "required", "SQL": "required"})

    def test_ingestion_infers_only_unambiguous_experience_level(self):
        inferred = process_job_records([record(experience_level="unspecified", title="Junior Data Analyst")])
        self.assertEqual(inferred["accepted"][0]["experience_level"], "junior")
        ambiguous = process_job_records([record(experience_level="unspecified", title="Senior Data Analyst", description="Graduate programme.")])
        self.assertEqual(ambiguous["accepted"][0]["experience_level"], "unspecified")

    def test_rejects_invalid_record_without_stopping_batch(self):
        result = process_job_records([
            record(),
            record(external_id="bad", source_url="not-a-url"),
            record(external_id="2"),
        ])
        self.assertEqual(result["summary"]["records_accepted"], 2)
        self.assertEqual(result["summary"]["records_rejected"], 1)

    def test_detects_repeated_source_identifier(self):
        result = process_job_records([record(), record()])
        self.assertEqual(result["summary"]["records_accepted"], 1)
        self.assertEqual(result["summary"]["source_duplicates"], 1)

    def test_flags_cross_source_fingerprint_without_merging(self):
        result = process_job_records([
            record(source="Jooble", external_id="1"),
            record(source="AnotherSource", external_id="abc"),
        ])
        self.assertEqual(result["summary"]["records_accepted"], 2)
        self.assertEqual(result["summary"]["cross_source_review_groups"], 1)
        self.assertEqual(len(result["cross_source_review"][0]["records"]), 2)

    def test_does_not_flag_fingerprint_match_from_same_source_only(self):
        result = process_job_records([
            record(external_id="1"),
            record(external_id="2"),
        ])
        self.assertEqual(result["summary"]["cross_source_review_groups"], 0)

    def test_accepts_jooble_adapter_output(self):
        adapted = normalise_jooble_job({
            "id": "j-1", "title": "Data Analyst", "company": "Example",
            "link": "https://jobs.example.com/j-1", "location": "Johannesburg",
            "snippet": "Analyse datasets and investigate trends.",
            "updated": "2026-12-01",
        })
        result = process_job_records([adapted])
        self.assertEqual(result["summary"]["records_accepted"], 1)
        self.assertEqual(result["accepted"][0]["source_name"], "Jooble")

    def test_accepts_jobicy_adapter_output_without_inventing_eligibility(self):
        adapted = normalise_jobicy_job({
            "id": 99, "jobTitle": "Data Analyst", "companyName": "Example",
            "jobDescription": "Analyse datasets and investigate trends.",
            "jobGeo": "Europe", "url": "https://jobs.example.com/99",
            "jobType": ["Full-time"], "jobLevel": "Entry Level",
            "pubDate": "2026-12-01",
        })
        result = process_job_records([adapted])
        self.assertEqual(result["summary"]["records_accepted"], 1)
        self.assertEqual(result["accepted"][0]["remote_scope"], "region")
        self.assertEqual(result["accepted"][0]["eligible_country_codes"], [])

    def test_counts_generator_input(self):
        result = process_job_records(record(external_id=str(i)) for i in range(3))
        self.assertEqual(result["summary"]["records_received"], 3)

    def test_does_not_infer_remote_or_eligibility(self):
        result = process_job_records([record(location_text="Remote - South Africa")])
        job = result["accepted"][0]
        self.assertEqual(job["work_arrangement"], "unspecified")
        self.assertEqual(job["remote_scope"], "unspecified")
        self.assertEqual(job["eligible_country_codes"], [])


if __name__ == "__main__":
    unittest.main()
