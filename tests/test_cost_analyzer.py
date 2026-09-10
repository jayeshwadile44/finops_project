import unittest
from app.analyzer.cost_analyzer import CostAnalyzer
from app.models.schemas import ServiceCharge

class TestCostAnalyzer(unittest.TestCase):

    def setUp(self):
        self.services = [
            ServiceCharge(service_name="Amazon Elastic Compute Cloud", total_usd=150.0),
            ServiceCharge(service_name="Amazon Relational Database Service", total_usd=30.0),
            ServiceCharge(service_name="Amazon Simple Storage Service", total_usd=20.0),
            ServiceCharge(service_name="AWS Key Management Service", total_usd=0.0)
        ]
        self.total_usd = 200.0

    def test_analyze_spend_ranking_and_percentages(self):
        result = CostAnalyzer.analyze_spend(self.services, self.total_usd)
        
        # Rankings (excluding zero-cost)
        top_services = result["top_services"]
        self.assertEqual(len(top_services), 3)
        self.assertEqual(top_services[0].service_name, "Amazon Elastic Compute Cloud")
        self.assertEqual(top_services[1].service_name, "Amazon Relational Database Service")
        self.assertEqual(top_services[2].service_name, "Amazon Simple Storage Service")
        
        # Percentages
        self.assertEqual(top_services[0].percentage_of_total, 75.0) # 150 / 200
        self.assertEqual(top_services[1].percentage_of_total, 15.0) # 30 / 200
        self.assertEqual(top_services[2].percentage_of_total, 10.0) # 20 / 200
        
        # Zero cost
        zero_cost_services = result["zero_cost_services"]
        self.assertEqual(len(zero_cost_services), 1)
        self.assertEqual(zero_cost_services[0].service_name, "AWS Key Management Service")

    def test_analyze_spend_concentration_risk_high(self):
        result = CostAnalyzer.analyze_spend(self.services, self.total_usd)
        
        risk = result["concentration_risk"]
        self.assertTrue(risk.is_high)
        self.assertEqual(risk.dominant_service, "Amazon Elastic Compute Cloud")
        self.assertEqual(risk.dominant_percentage, 75.0)

    def test_analyze_spend_concentration_risk_low(self):
        balanced_services = [
            ServiceCharge(service_name="Amazon Elastic Compute Cloud", total_usd=100.0),
            ServiceCharge(service_name="Amazon Relational Database Service", total_usd=100.0)
        ]
        result = CostAnalyzer.analyze_spend(balanced_services, 200.0)
        
        risk = result["concentration_risk"]
        self.assertFalse(risk.is_high)
        self.assertEqual(risk.dominant_service, "")
        self.assertEqual(risk.dominant_percentage, 0.0)

    def test_analyze_spend_zero_total(self):
        zero_services = [
            ServiceCharge(service_name="Amazon Elastic Compute Cloud", total_usd=0.0),
        ]
        result = CostAnalyzer.analyze_spend(zero_services, 0.0)
        
        self.assertEqual(len(result["top_services"]), 0)
        self.assertEqual(len(result["zero_cost_services"]), 1)
        self.assertFalse(result["concentration_risk"].is_high)

if __name__ == '__main__':
    unittest.main()
