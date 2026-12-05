import unittest
from classification.skills import extract_job_skills


class SkillExtractionTests(unittest.TestCase):
    def test_plain_mentions_are_not_promoted_to_requirements(self):
        result = extract_job_skills("The team uses Python, SQL and Power BI.")
        self.assertEqual({item["requirement_type"] for item in result}, {"mentioned"})

    def test_explicit_required_language_marks_skill_required(self):
        result = extract_job_skills("Required skills: Python and SQL. Tableau is used by the team.")
        by_name = {item["name"]: item["requirement_type"] for item in result}
        self.assertEqual(by_name["Python"], "required")
        self.assertEqual(by_name["SQL"], "required")
        self.assertEqual(by_name["Tableau"], "mentioned")

    def test_preferred_language_marks_skill_preferred(self):
        result = extract_job_skills("Power BI is nice to have. Python is used daily.")
        by_name = {item["name"]: item["requirement_type"] for item in result}
        self.assertEqual(by_name["Power BI"], "preferred")
        self.assertEqual(by_name["Python"], "mentioned")

    def test_mixed_requirement_labels_in_one_sentence_stay_skill_specific(self):
        result = extract_job_skills("SQL is required, while Power BI is preferred.")
        by_name = {item["name"]: item["requirement_type"] for item in result}
        self.assertEqual(by_name["SQL"], "required")
        self.assertEqual(by_name["Power BI"], "preferred")

    def test_negated_requirement_is_not_marked_required(self):
        result = extract_job_skills("Python is not required, but SQL is required.")
        by_name = {item["name"]: item["requirement_type"] for item in result}
        self.assertEqual(by_name["Python"], "mentioned")
        self.assertEqual(by_name["SQL"], "required")

    def test_structured_source_fields_override_description_mentions(self):
        result = extract_job_skills(
            "Python and SQL are used in the team.",
            structured_required=["SQL"], structured_preferred=["Power BI"],
        )
        by_name = {item["name"]: item["requirement_type"] for item in result}
        self.assertEqual(by_name["SQL"], "required")
        self.assertEqual(by_name["Power BI"], "preferred")
        self.assertEqual(by_name["Python"], "mentioned")

    def test_repeated_skill_uses_strongest_evidence(self):
        result = extract_job_skills("Python is used. Python is required.")
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["requirement_type"], "required")

    def test_unknown_terms_are_not_invented(self):
        result = extract_job_skills("Experience with a proprietary tool named QuantumFlux.")
        self.assertEqual(result, [])

    def test_longer_skill_names_suppress_nested_aliases(self):
        result = extract_job_skills("Experience with Microsoft SQL Server.")
        self.assertEqual([item["name"] for item in result], ["Microsoft SQL Server"])

    def test_non_string_description_is_safe(self):
        self.assertEqual(extract_job_skills(None), [])

    def test_word_boundaries_avoid_partial_matches(self):
        result = extract_job_skills("The candidate works with SQLAlchemy.")
        self.assertNotIn("SQL", [item["name"] for item in result])


if __name__ == "__main__":
    unittest.main()
