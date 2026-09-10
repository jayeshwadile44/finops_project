"""
Unit tests for app.parser.normalizer.Normalizer
"""
import unittest
from app.parser.normalizer import Normalizer


class TestNormalizerCleanFloat(unittest.TestCase):
    """Tests for Normalizer.clean_float()"""

    def test_none_returns_zero(self):
        self.assertEqual(Normalizer.clean_float(None), 0.0)

    def test_integer_input(self):
        self.assertEqual(Normalizer.clean_float(42), 42.0)

    def test_float_input(self):
        self.assertAlmostEqual(Normalizer.clean_float(3.14), 3.14)

    def test_plain_string_number(self):
        self.assertEqual(Normalizer.clean_float("99.99"), 99.99)

    def test_string_with_commas(self):
        self.assertEqual(Normalizer.clean_float("1,234.56"), 1234.56)

    def test_string_with_dollar_sign(self):
        self.assertEqual(Normalizer.clean_float("$250.00"), 250.00)

    def test_string_with_rupee_sign(self):
        self.assertAlmostEqual(Normalizer.clean_float("₹9,125.50"), 9125.50)

    def test_string_with_whitespace(self):
        self.assertEqual(Normalizer.clean_float("  100.00  "), 100.00)

    def test_invalid_string_returns_zero(self):
        self.assertEqual(Normalizer.clean_float("not-a-number"), 0.0)

    def test_empty_string_returns_zero(self):
        self.assertEqual(Normalizer.clean_float(""), 0.0)

    def test_zero_float_string(self):
        self.assertEqual(Normalizer.clean_float("0.00"), 0.0)

    def test_large_number_with_commas(self):
        self.assertEqual(Normalizer.clean_float("1,000,000.99"), 1_000_000.99)


class TestNormalizerNormalizeServices(unittest.TestCase):
    """Tests for Normalizer.normalize_services()"""

    def test_basic_normalization(self):
        raw = [
            {"service_name": "Amazon EC2", "total_usd": "100.00", "charges_usd": "80.00", "gst_usd": "20.00"}
        ]
        result = Normalizer.normalize_services(raw)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["service_name"], "Amazon EC2")
        self.assertAlmostEqual(result[0]["total_usd"], 100.0)
        self.assertAlmostEqual(result[0]["charges_usd"], 80.0)
        self.assertAlmostEqual(result[0]["gst_usd"], 20.0)

    def test_missing_service_name_defaults_to_unknown(self):
        raw = [{"total_usd": "50.00"}]
        result = Normalizer.normalize_services(raw)
        self.assertEqual(result[0]["service_name"], "Unknown")

    def test_missing_cost_fields_default_to_zero(self):
        raw = [{"service_name": "Some Service"}]
        result = Normalizer.normalize_services(raw)
        self.assertEqual(result[0]["total_usd"], 0.0)
        self.assertEqual(result[0]["charges_usd"], 0.0)
        self.assertEqual(result[0]["gst_usd"], 0.0)

    def test_empty_list_returns_empty_list(self):
        result = Normalizer.normalize_services([])
        self.assertEqual(result, [])

    def test_multiple_services_normalized(self):
        raw = [
            {"service_name": "Service A", "total_usd": "1,200.50", "charges_usd": "1,000.00", "gst_usd": "200.50"},
            {"service_name": "Service B", "total_usd": "$0.00", "charges_usd": "0.00", "gst_usd": "0.00"},
        ]
        result = Normalizer.normalize_services(raw)
        self.assertEqual(len(result), 2)
        self.assertAlmostEqual(result[0]["total_usd"], 1200.50)
        self.assertEqual(result[1]["total_usd"], 0.0)

    def test_numeric_values_passed_directly(self):
        """Ensure already-numeric values are accepted without errors."""
        raw = [{"service_name": "Direct Numbers", "total_usd": 42.5, "charges_usd": 40.0, "gst_usd": 2.5}]
        result = Normalizer.normalize_services(raw)
        self.assertAlmostEqual(result[0]["total_usd"], 42.5)


if __name__ == "__main__":
    unittest.main()
