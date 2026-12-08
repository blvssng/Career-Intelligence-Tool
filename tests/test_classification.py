import unittest

from classification.rules import classify_job


class ClassificationTests(unittest.TestCase):
    def categories(self, title, description, skills=()):
        return {result.category for result in classify_job(title, description, skills)}

    def test_data_analyst_role_is_analytics(self):
        found = self.categories(
            "Data Analyst",
            "Analyse datasets, investigate trends and communicate business insights.",
            ["Excel", "data visualisation"],
        )
        self.assertIn("analytics", found)

    def test_data_engineer_role_is_engineering(self):
        found = self.categories(
            "Data Engineer",
            "Build data pipelines and maintain data ingestion and transformation.",
            ["Apache Airflow", "dbt"],
        )
        self.assertIn("engineering", found)

    def test_data_scientist_role_is_science(self):
        found = self.categories(
            "Data Scientist",
            "Develop machine learning models and perform model evaluation.",
            ["scikit-learn", "experimental design"],
        )
        self.assertIn("science", found)

    def test_bi_role_is_business_intelligence(self):
        found = self.categories(
            "BI Analyst",
            "Develop dashboards and KPI reporting for management reporting.",
            ["Power BI", "DAX"],
        )
        self.assertIn("bi", found)

    def test_generic_software_engineer_is_not_classified_from_python_alone(self):
        found = self.categories(
            "Software Engineer",
            "Build and maintain web services and application features.",
            ["Python", "PostgreSQL"],
        )
        self.assertEqual(found, set())

    def test_analytics_engineer_can_have_multiple_categories(self):
        found = self.categories(
            "Analytics Engineer",
            "Build data pipelines and data warehouse transformations. "
            "Develop dashboards and semantic models for business intelligence.",
            ["dbt", "Power BI"],
        )
        self.assertIn("engineering", found)
        self.assertIn("bi", found)

    def test_low_evidence_category_is_not_returned(self):
        self.assertEqual(self.categories("Analyst", "Works with data."), set())

    def test_description_mentions_are_not_misreported_as_required_skills(self):
        result = classify_job(
            "Data Analyst",
            "Analyse datasets. Excel is mentioned in a historical example.",
        )
        analytics = next(item for item in result if item.category == "analytics")
        self.assertEqual(analytics.evidence["skills"], ())

    def test_negated_responsibilities_and_skills_are_not_positive_evidence(self):
        found = self.categories(
            "Software Engineer",
            "Not responsible for building data pipelines. No machine learning models are developed.",
            ["Power BI is not required"],
        )
        self.assertEqual(found, set())

    def test_explicit_required_skills_are_counted(self):
        result = classify_job("Analyst", "Develop dashboards for business users.", ["Power BI", "DAX"])
        bi = next(item for item in result if item.category == "bi")
        self.assertEqual(set(bi.evidence["skills"]), {"power bi", "dax"})


if __name__ == "__main__":
    unittest.main()
