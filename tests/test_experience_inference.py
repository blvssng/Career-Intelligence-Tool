import unittest
from classification.experience import infer_experience_level


class ExperienceInferenceTests(unittest.TestCase):
    def test_unambiguous_title_phrase_is_inferred(self):
        self.assertEqual(infer_experience_level({"title": "Junior Data Analyst"}), "junior")

    def test_explicit_level_takes_precedence(self):
        self.assertEqual(infer_experience_level({"experience_level": "senior", "title": "Junior Analyst"}), "senior")

    def test_aliases_are_normalised(self):
        self.assertEqual(infer_experience_level({"experience_level": "Entry Level"}), "entry")
        self.assertEqual(infer_experience_level({"experience_level": "mid-level"}), "intermediate")

    def test_conflicting_phrases_remain_unspecified(self):
        self.assertEqual(infer_experience_level({
            "title": "Senior Data Analyst", "description": "Graduate programme."
        }), "unspecified")

    def test_no_clear_phrase_remains_unspecified(self):
        self.assertEqual(infer_experience_level({"title": "Data Analyst", "description": "Analyse data."}), "unspecified")

    def test_invalid_input_is_safe(self):
        self.assertEqual(infer_experience_level(None), "unspecified")


if __name__ == "__main__":
    unittest.main()
