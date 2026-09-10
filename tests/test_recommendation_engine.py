import unittest
from app.analyzer.recommendation_engine import RecommendationEngine
from app.models.schemas import ServiceCharge, ConcentrationRisk

class TestRecommendationEngine(unittest.TestCase):

    def setUp(self):
        self.services = [
            ServiceCharge(service_name="Amazon Elastic Compute Cloud", total_usd=150.0),
            ServiceCharge(service_name="Amazon Relational Database Service", total_usd=30.0),
            ServiceCharge(service_name="Amazon Simple Storage Service", total_usd=20.0),
            ServiceCharge(service_name="Amazon Virtual Private Cloud", total_usd=10.0)
        ]

    def test_generate_recommendations_no_risk(self):
        risk = ConcentrationRisk(is_high=False)
        recs = RecommendationEngine.generate_recommendations(self.services, risk, is_summary=False)
        
        # It processes top 3
        # Since EC2 and S3 are in the rules, but RDS is not, we expect 2 specific recs
        self.assertEqual(len(recs), 2)
        services_in_recs = [r.service for r in recs]
        self.assertIn("Amazon Elastic Compute Cloud", services_in_recs)
        self.assertIn("Amazon Simple Storage Service", services_in_recs)

    def test_generate_recommendations_high_risk(self):
        # When risk is high, it should only generate recommendations for the dominant service
        risk = ConcentrationRisk(is_high=True, dominant_service="Amazon Elastic Compute Cloud", dominant_percentage=80.0)
        recs = RecommendationEngine.generate_recommendations(self.services, risk, is_summary=False)
        
        self.assertEqual(len(recs), 1)
        self.assertEqual(recs[0].service, "Amazon Elastic Compute Cloud")
        self.assertEqual(recs[0].priority, "High")

    def test_generate_recommendations_summary_included(self):
        risk = ConcentrationRisk(is_high=False)
        recs = RecommendationEngine.generate_recommendations(self.services, risk, is_summary=True)
        
        # The last recommendation should be the generic summary
        self.assertTrue(any(r.service == "General" for r in recs))
        self.assertEqual(recs[-1].title, "Deeper Analysis Required")

    def test_generate_recommendations_fuzzy_match(self):
        custom_service = [ServiceCharge(service_name="My Custom Amazon Elastic Compute Cloud App", total_usd=100.0)]
        risk = ConcentrationRisk(is_high=False)
        recs = RecommendationEngine.generate_recommendations(custom_service, risk, is_summary=False)
        
        # Should fuzzy match "Amazon Elastic Compute Cloud"
        self.assertEqual(len(recs), 1)
        self.assertEqual(recs[0].priority, "High")
        self.assertEqual(recs[0].title, "EC2 Efficiency Review")

if __name__ == '__main__':
    unittest.main()
