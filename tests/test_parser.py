import unittest
from app.parser.bill_extractor import BillExtractor


class TestBillExtractor(unittest.TestCase):
    """
    Tests for BillExtractor using mock text that matches the real AWS billing
    statement format expected by the regex patterns in bill_extractor.py.
    """

    def setUp(self):
        # Metadata mock: matches all patterns in BillExtractor.extract_metadata()
        self.metadata_text = (
            "Account number: 123456789012\n"
            "Statement Number: STMT2025031\n"
            "Statement Date: April 8, 2026\n"
            "billing period March 1 - March 31, 2026\n"
            "Total for this statement in USD USD 110.00\n"
            "12345 INR 9,125.50\n"
            "1 USD = 82.9590 INR\n"
        )

        # Service charges mock: matches BillExtractor.extract_service_charges()
        # Requires a "Detail\n" separator and rows like:
        #   ServiceName USD X.XX
        #   Charges USD X.XX
        #   GST    USD X.XX
        self.services_text = (
            "Detail\n"
            "Amazon Elastic Compute Cloud USD 100.00\n"
            "Charges USD 80.00\n"
            "GST USD 20.00\n"
            "Amazon Simple Storage Service USD 10.00\n"
            "Charges USD 8.00\n"
            "GST USD 2.00\n"
        )

    # ------------------------------------------------------------------
    # extract_metadata tests
    # ------------------------------------------------------------------

    def test_extract_account_number(self):
        metadata = BillExtractor.extract_metadata(self.metadata_text)
        self.assertEqual(metadata["account_number"], "123456789012")

    def test_extract_statement_number(self):
        metadata = BillExtractor.extract_metadata(self.metadata_text)
        self.assertEqual(metadata["statement_number"], "STMT2025031")

    def test_extract_total_usd(self):
        metadata = BillExtractor.extract_metadata(self.metadata_text)
        self.assertEqual(metadata["total_usd"], "110.00")

    def test_extract_billing_period_start(self):
        metadata = BillExtractor.extract_metadata(self.metadata_text)
        self.assertEqual(metadata["billing_period_start"], "March 1")

    def test_extract_billing_period_end(self):
        metadata = BillExtractor.extract_metadata(self.metadata_text)
        self.assertIn("March 31, 2026", metadata["billing_period_end"])

    def test_extract_conversion_rate(self):
        metadata = BillExtractor.extract_metadata(self.metadata_text)
        self.assertIn("82.9590", metadata["conversion_rate"])

    def test_extract_total_inr(self):
        metadata = BillExtractor.extract_metadata(self.metadata_text)
        self.assertEqual(metadata["total_inr"], "9,125.50")

    def test_extract_metadata_missing_fields_returns_partial(self):
        """Unrecognised text should return an empty dict without raising."""
        metadata = BillExtractor.extract_metadata("No useful data here.")
        self.assertIsInstance(metadata, dict)

    # ------------------------------------------------------------------
    # extract_service_charges tests
    # ------------------------------------------------------------------

    def test_extract_two_services(self):
        services = BillExtractor.extract_service_charges(self.services_text)
        self.assertEqual(len(services), 2)

    def test_first_service_name(self):
        services = BillExtractor.extract_service_charges(self.services_text)
        self.assertEqual(services[0]["service_name"], "Amazon Elastic Compute Cloud")

    def test_first_service_total_usd(self):
        services = BillExtractor.extract_service_charges(self.services_text)
        self.assertEqual(services[0]["total_usd"], "100.00")

    def test_first_service_charges_and_gst(self):
        services = BillExtractor.extract_service_charges(self.services_text)
        self.assertEqual(services[0]["charges_usd"], "80.00")
        self.assertEqual(services[0]["gst_usd"], "20.00")

    def test_second_service_name(self):
        services = BillExtractor.extract_service_charges(self.services_text)
        self.assertEqual(services[1]["service_name"], "Amazon Simple Storage Service")

    def test_no_detail_section_returns_empty(self):
        """Text without 'Detail\n' section should return an empty list."""
        services = BillExtractor.extract_service_charges("Some text without detail section.")
        self.assertEqual(services, [])

    def test_empty_text_returns_empty(self):
        services = BillExtractor.extract_service_charges("")
        self.assertEqual(services, [])


if __name__ == "__main__":
    unittest.main()
