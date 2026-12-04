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


if __name__ == "__main__":
    unittest.main()
