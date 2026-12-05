import unittest
from unittest.mock import MagicMock
from dashboard_data import fetch_dashboard_metrics, fetch_jobs, fetch_source_health, fetch_market_insights

class DashboardDataTests(unittest.TestCase):
    def test_fetch_jobs_builds_parameterized_filters(self):
        cursor = MagicMock()
        cursor.fetchall.return_value = []
        connection = MagicMock()
        connection.cursor.return_value = cursor
        self.assertEqual(fetch_jobs(connection, search="data analyst", category="analytics",
            experience_level="junior", work_arrangement="remote", remote_scope="worldwide", country_code="ZA", limit=50), [])
        sql, params = cursor.execute.call_args.args
        self.assertIn("ILIKE %s", sql)
        self.assertIn("cat.code=%s", sql)
        self.assertEqual(params, ("%data analyst%", "%data analyst%", "%data analyst%", "analytics", "junior", "remote", "worldwide", "ZA", 50))
        cursor.close.assert_called_once()

    def test_fetch_jobs_rejects_invalid_limit(self):
        connection = MagicMock()
        for value in (0, 1001, True, "10"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                fetch_jobs(connection, limit=value)
        connection.cursor.assert_not_called()

    def test_fetch_jobs_rejects_invalid_country_code(self):
        connection = MagicMock()
        for value in ("Z", "ZAF", "1A"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                fetch_jobs(connection, country_code=value)
        connection.cursor.assert_not_called()

    def test_fetch_jobs_surfaces_database_error(self):
        cursor = MagicMock()
        cursor.execute.side_effect = RuntimeError("query failed")
        connection = MagicMock()
        connection.cursor.return_value = cursor
        with self.assertRaisesRegex(RuntimeError, "Could not load vacancies"):
            fetch_jobs(connection)
        cursor.close.assert_called_once()

    def test_fetch_source_health_maps_empty_result(self):
        cursor = MagicMock()
        cursor.fetchall.return_value = []
        connection = MagicMock()
        connection.cursor.return_value = cursor
        self.assertEqual(fetch_source_health(connection), [])
        cursor.close.assert_called_once()

    def test_market_insights_returns_all_aggregate_sections(self):
        cursor = MagicMock()
        cursor.fetchall.return_value = []
        connection = MagicMock()
        connection.cursor.return_value = cursor
        result = fetch_market_insights(connection)
        self.assertEqual(set(result), {"categories", "countries", "experience", "skills", "weekly_postings"})
        self.assertEqual(cursor.execute.call_count, 5)
        cursor.close.assert_called_once()

    def test_fetch_metrics_maps_tuple_row(self):
        cursor = MagicMock()
        cursor.fetchone.return_value = (12, 4, 3)
        connection = MagicMock()
        connection.cursor.return_value = cursor
        self.assertEqual(fetch_dashboard_metrics(connection), {
            "active_jobs": 12, "south_africa_jobs": 4, "posted_last_7_days": 3})
        cursor.close.assert_called_once()

if __name__ == "__main__":
    unittest.main()
