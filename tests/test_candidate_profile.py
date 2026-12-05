import copy
import json
import unittest
from pathlib import Path

from candidate_profile.validation import ProfileValidationError, validate_profile


SAMPLE_PATH = Path(__file__).resolve().parents[1] / "examples" / "sample_candidate_profile.json"


class CandidateProfileValidationTests(unittest.TestCase):
    def setUp(self):
        self.profile = json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))

    def test_fictional_sample_profile_is_valid(self):
        validate_profile(self.profile)

    def test_rejects_unknown_evidence_reference(self):
        profile = copy.deepcopy(self.profile)
        profile["skills"][0]["evidence_refs"] = ["missing-evidence"]
        with self.assertRaisesRegex(ProfileValidationError, "unknown evidence"):
            validate_profile(profile)

    def test_rejects_unsupported_category(self):
        profile = copy.deepcopy(self.profile)
        profile["career_targets"][0]["category"] = "product"
        with self.assertRaisesRegex(ProfileValidationError, "category"):
            validate_profile(profile)

    def test_rejects_duplicate_evidence_ids(self):
        profile = copy.deepcopy(self.profile)
        profile["evidence"].append(copy.deepcopy(profile["evidence"][0]))
        with self.assertRaisesRegex(ProfileValidationError, "duplicate evidence"):
            validate_profile(profile)

    def test_rejects_invalid_date(self):
        profile = copy.deepcopy(self.profile)
        profile["education"][0]["start_date"] = "2025-99"
        with self.assertRaisesRegex(ProfileValidationError, "YYYY-MM"):
            validate_profile(profile)

    def test_rejects_unsupported_work_arrangement(self):
        profile = copy.deepcopy(self.profile)
        profile["preferences"]["work_arrangements"].append("anywhere")
        with self.assertRaisesRegex(ProfileValidationError, "work_arrangements"):
            validate_profile(profile)

    def test_rejects_non_object_career_target(self):
        profile = copy.deepcopy(self.profile)
        profile["career_targets"][0] = "Data Analyst"
        with self.assertRaisesRegex(ProfileValidationError, "career_targets\[0\].*object"):
            validate_profile(profile)

    def test_rejects_non_string_evidence_reference(self):
        profile = copy.deepcopy(self.profile)
        profile["skills"][0]["evidence_refs"] = [123]
        with self.assertRaisesRegex(ProfileValidationError, "must be a non-empty string"):
            validate_profile(profile)

    def test_rejects_end_date_before_start_date(self):
        profile = copy.deepcopy(self.profile)
        profile["education"][0]["start_date"] = "2024-01"
        profile["education"][0]["end_date"] = "2023-12"
        with self.assertRaisesRegex(ProfileValidationError, "end_date must not be before"):
            validate_profile(profile)

    def test_rejects_non_text_responsibility(self):
        profile = copy.deepcopy(self.profile)
        profile["experience"][0]["responsibilities"][0] = None
        with self.assertRaisesRegex(ProfileValidationError, "responsibilities\[0\]"):
            validate_profile(profile)

    def test_rejects_invalid_country_code(self):
        profile = copy.deepcopy(self.profile)
        profile["identity"]["country_code"] = "South Africa"
        with self.assertRaisesRegex(ProfileValidationError, "two-letter uppercase ISO"):
            validate_profile(profile)

    def test_rejects_duplicate_target_priorities(self):
        profile = copy.deepcopy(self.profile)
        profile["career_targets"][1]["priority"] = profile["career_targets"][0]["priority"]
        with self.assertRaisesRegex(ProfileValidationError, "duplicate career target priority"):
            validate_profile(profile)


if __name__ == "__main__":
    unittest.main()
