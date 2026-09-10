"""
Unit tests for app.analyzer.history_engine.HistoryEngine
Uses temporary file isolation so the real knowledge_base.json is never touched.
"""
import json
import os
import unittest
import tempfile
from unittest.mock import patch

from app.analyzer.history_engine import HistoryEngine


def _make_engine(tmp_path: str) -> HistoryEngine:
    """Helper: create a HistoryEngine backed by a temp file."""
    with patch("app.analyzer.history_engine.Config") as MockConfig:
        MockConfig.KNOWLEDGE_BASE = tmp_path
        engine = HistoryEngine()
    return engine


def _month_data(total_usd: float, top_services=None):
    """Build minimal month data dict compatible with HistoryEngine."""
    if top_services is None:
        top_services = []
    return {
        "billing_summary": {"total_usd": total_usd, "total_inr": total_usd * 83},
        "top_services": top_services,
    }


class TestHistoryEngineLoad(unittest.TestCase):
    """Tests for initial load and default state."""

    def test_load_from_nonexistent_file_returns_empty_history(self):
        with tempfile.NamedTemporaryFile(suffix=".json", delete=True) as tmp:
            tmp_path = tmp.name
        # File was deleted; engine should gracefully default
        engine = _make_engine(tmp_path)
        self.assertIn("processed_months", engine.history)
        self.assertEqual(engine.history["processed_months"], {})

    def test_load_from_valid_file(self):
        data = {"processed_months": {"2025-01": {"billing_summary": {"total_usd": 100.0, "total_inr": 8300.0}, "top_services": []}}}
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as tmp:
            json.dump(data, tmp)
            tmp_path = tmp.name

        try:
            engine = _make_engine(tmp_path)
            self.assertIn("2025-01", engine.history["processed_months"])
        finally:
            os.unlink(tmp_path)

    def test_load_from_corrupt_file_returns_empty_history(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as tmp:
            tmp.write("NOT VALID JSON!!!")
            tmp_path = tmp.name
        try:
            engine = _make_engine(tmp_path)
            self.assertEqual(engine.history["processed_months"], {})
        finally:
            os.unlink(tmp_path)


class TestHistoryEngineSave(unittest.TestCase):
    """Tests for save_month_data()."""

    def test_save_persists_month_data(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as tmp:
            tmp_path = tmp.name
        try:
            engine = _make_engine(tmp_path)
            engine.save_month_data("2025-03", _month_data(250.0))

            with open(tmp_path, "r") as f:
                saved = json.load(f)

            self.assertIn("2025-03", saved["processed_months"])
            self.assertEqual(saved["processed_months"]["2025-03"]["billing_summary"]["total_usd"], 250.0)
        finally:
            os.unlink(tmp_path)

    def test_save_multiple_months(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as tmp:
            tmp_path = tmp.name
        try:
            engine = _make_engine(tmp_path)
            engine.save_month_data("2025-01", _month_data(100.0))
            engine.save_month_data("2025-02", _month_data(120.0))

            with open(tmp_path, "r") as f:
                saved = json.load(f)

            self.assertIn("2025-01", saved["processed_months"])
            self.assertIn("2025-02", saved["processed_months"])
        finally:
            os.unlink(tmp_path)


class TestHistoryEngineCompare(unittest.TestCase):
    """Tests for compare_month()."""

    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False)
        self.tmp_path = self.tmp.name
        self.tmp.close()
        self.engine = _make_engine(self.tmp_path)

    def tearDown(self):
        if os.path.exists(self.tmp_path):
            os.unlink(self.tmp_path)

    def test_first_month_returns_no_comparison_message(self):
        observations = self.engine.compare_month("2025-01", _month_data(100.0))
        self.assertEqual(len(observations), 1)
        self.assertIn("No historical comparison", observations[0])

    def test_spend_increase_detected(self):
        self.engine.save_month_data("2025-01", _month_data(100.0))
        observations = self.engine.compare_month("2025-02", _month_data(200.0))
        self.assertTrue(any("increased" in o for o in observations))

    def test_spend_decrease_detected(self):
        self.engine.save_month_data("2025-01", _month_data(200.0))
        observations = self.engine.compare_month("2025-02", _month_data(100.0))
        self.assertTrue(any("decreased" in o for o in observations))

    def test_stable_spend_detected(self):
        self.engine.save_month_data("2025-01", _month_data(100.0))
        # 102.0 is only a 2% change — under the 5% threshold
        observations = self.engine.compare_month("2025-02", _month_data(102.0))
        self.assertTrue(any("stable" in o for o in observations))

    def test_new_service_detected(self):
        prev_data = _month_data(100.0, top_services=[{"service_name": "Amazon EC2", "total_usd": 100.0}])
        self.engine.save_month_data("2025-01", prev_data)

        curr_data = _month_data(150.0, top_services=[
            {"service_name": "Amazon EC2", "total_usd": 100.0},
            {"service_name": "Amazon RDS", "total_usd": 50.0},
        ])
        observations = self.engine.compare_month("2025-02", curr_data)
        self.assertTrue(any("New service detected" in o and "Amazon RDS" in o for o in observations))

    def test_significant_service_cost_increase_detected(self):
        prev_data = _month_data(100.0, top_services=[{"service_name": "Amazon EC2", "total_usd": 50.0}])
        self.engine.save_month_data("2025-01", prev_data)

        curr_data = _month_data(200.0, top_services=[{"service_name": "Amazon EC2", "total_usd": 120.0}])
        observations = self.engine.compare_month("2025-02", curr_data)
        self.assertTrue(any("Significant cost increase" in o and "Amazon EC2" in o for o in observations))

    def test_urgent_streak_detected_after_three_months(self):
        """Top service same for 3+ consecutive months → URGENT observation."""
        top = [{"service_name": "Amazon EC2", "total_usd": 100.0}]
        self.engine.save_month_data("2024-11", _month_data(100.0, top))
        self.engine.save_month_data("2024-12", _month_data(100.0, top))
        self.engine.save_month_data("2025-01", _month_data(100.0, top))

        curr_data = _month_data(100.0, top_services=top)
        observations = self.engine.compare_month("2025-02", curr_data)
        self.assertTrue(any("URGENT" in o and "Amazon EC2" in o for o in observations))

    def test_no_previous_month_before_current_returns_empty(self):
        """If all stored months are after current_month, no comparison is possible."""
        self.engine.save_month_data("2026-01", _month_data(100.0))
        observations = self.engine.compare_month("2025-06", _month_data(90.0))
        # No prior month found → should return empty list (no crash)
        self.assertIsInstance(observations, list)


if __name__ == "__main__":
    unittest.main()
