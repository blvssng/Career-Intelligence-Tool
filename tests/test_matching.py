import copy
import json
import unittest
from pathlib import Path

from matching.engine import assess_eligibility, infer_experience_level, market_priority, match_job_to_candidate

SAMPLE = Path(__file__).resolve().parents[1] / "examples" / "sample_candidate_profile.json"


class MatchingEngineTests(unittest.TestCase):
    def setUp(self):
        self.profile = json.loads(SAMPLE.read_text(encoding="utf-8"))
        self.job = {
            "title": "Junior Data Analyst",
            "description": "Analyse datasets and prepare business reports.",
            "required_skills": ["SQL", "Excel"],
            "preferred_skills": ["Power BI"],
            "category_assignments": [{"category": "analytics"}],
            "experience_level": "junior",
            "work_arrangement": "remote",
            "remote_scope": "unspecified",
        }

    def test_match_is_explainable_and_uses_only_profile_skills(self):
        result = match_job_to_candidate(self.profile, self.job)
        self.assertEqual(result["matched_required_skills"], ["sql"])
        self.assertEqual(result["missing_required_skills"], ["excel"])
        self.assertEqual(result["matched_preferred_skills"], ["power bi"])
        self.assertEqual(result["category_fit"], True)
        self.assertEqual(result["experience_level_fit"], True)
        self.assertIsInstance(result["score"], float)
        self.assertIn("not a probability", result["score_meaning"])

    def test_description_mentions_do_not_become_candidate_skills(self):
        job = copy.deepcopy(self.job)
        job["description"] += " Python, Tableau and Snowflake are mentioned."
        result = match_job_to_candidate(self.profile, job)
        self.assertNotIn("python", result["matched_required_skills"])
        self.assertNotIn("tableau", result["matched_preferred_skills"])

    def test_no_vacancy_skill_data_does_not_invent_skill_fit(self):
        job = {"title": "Data Analyst", "description": "Requires SQL and Excel."}
        result = match_job_to_candidate(self.profile, job)
        self.assertIsNone(result["score"])
        self.assertEqual(result["components"], {})

    def test_unknown_seniority_is_preserved(self):
        self.assertEqual(infer_experience_level({"title": "Data Analyst", "description": "Work with teams."}), "unspecified")

    def test_conflicting_seniority_phrases_are_unknown(self):
        self.assertEqual(infer_experience_level({"title": "Senior Data Analyst", "description": "Graduate programme."}), "unspecified")

    def test_explicit_level_takes_precedence(self):
        self.assertEqual(infer_experience_level({"experience_level": "entry", "title": "Senior Analyst"}), "entry")

    def test_worldwide_remote_is_eligible_for_profile_country(self):
        result = assess_eligibility(self.profile, {"work_arrangement": "remote", "remote_scope": "worldwide"})
        self.assertEqual(result["status"], "possibly_eligible")

    def test_remote_without_scope_remains_unknown(self):
        result = assess_eligibility(self.profile, {"work_arrangement": "remote", "remote_scope": "unspecified"})
        self.assertEqual(result["status"], "unknown")

    def test_explicit_country_exclusion_is_ineligible(self):
        result = assess_eligibility(self.profile, {
            "work_arrangement": "remote", "remote_scope": "listed_countries",
            "eligible_country_codes": ["US", "GB"],
        })
        self.assertEqual(result["status"], "ineligible")

    def test_same_country_onsite_is_only_possibly_eligible(self):
        result = assess_eligibility(self.profile, {"work_arrangement": "onsite", "country_code": "ZA"})
        self.assertEqual(result["status"], "possibly_eligible")

    def test_foreign_onsite_without_relocation_evidence_is_unknown(self):
        result = assess_eligibility(self.profile, {"work_arrangement": "onsite", "country_code": "GB"})
        self.assertEqual(result["status"], "unknown")

    def test_foreign_onsite_with_relocation_explicitly_unavailable_is_ineligible(self):
        result = assess_eligibility(self.profile, {
            "work_arrangement": "onsite", "country_code": "GB", "relocation_required": False,
        })
        self.assertEqual(result["status"], "ineligible")

    def test_preferred_skills_can_be_scored_when_no_required_skills(self):
        job = {"preferred_skills": ["SQL"], "work_arrangement": "remote"}
        result = match_job_to_candidate(self.profile, job)
        self.assertEqual(result["components"]["skills"], 100.0)

    def test_required_skills_are_fully_weighted_when_no_preferred_skills_exist(self):
        job = {"required_skills": ["SQL"], "work_arrangement": "remote"}
        result = match_job_to_candidate(self.profile, job)
        self.assertEqual(result["components"]["skills"], 100.0)

    def test_empty_candidate_skills_do_not_match(self):
        profile = copy.deepcopy(self.profile)
        profile["skills"] = []
        result = match_job_to_candidate(profile, self.job)
        self.assertEqual(result["matched_required_skills"], [])
        self.assertEqual(result["missing_required_skills"], ["excel", "sql"])

    def test_market_priority_keeps_south_africa_as_dedicated_local_market(self):
        self.assertEqual(market_priority({"country_code": "ZA", "work_arrangement": "onsite"})["rank"], 0)

    def test_remote_market_priority_orders_us_uk_europe_then_other(self):
        cases = [
            ({"country_code": "US", "work_arrangement": "remote"}, 1),
            ({"country_code": "GB", "work_arrangement": "remote"}, 2),
            ({"country_code": "DE", "work_arrangement": "remote"}, 3),
            ({"location_text": "Europe", "work_arrangement": "remote"}, 3),
            ({"country_code": "AU", "work_arrangement": "remote"}, 4),
        ]
        for job, expected in cases:
            with self.subTest(job=job):
                self.assertEqual(market_priority(job)["rank"], expected)

    def test_non_remote_international_roles_are_not_given_remote_priority(self):
        result = market_priority({"country_code": "GB", "work_arrangement": "onsite"})
        self.assertEqual(result["rank"], 5)

    def test_market_priority_does_not_change_eligibility_or_fit(self):
        job = {"title": "Data Analyst", "work_arrangement": "remote", "country_code": "US"}
        result = match_job_to_candidate(self.profile, job)
        self.assertEqual(result["market_priority"]["rank"], 1)
        self.assertEqual(result["eligibility"]["status"], "unknown")

    def test_invalid_inputs_raise_type_error(self):
        with self.assertRaises(TypeError):
            match_job_to_candidate([], self.job)


if __name__ == "__main__":
    unittest.main()
