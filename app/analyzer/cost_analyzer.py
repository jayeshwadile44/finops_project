from typing import List, Dict, Any
from ..models.schemas import ServiceCharge, ConcentrationRisk
from ..utils.logger import setup_logger

logger = setup_logger(__name__)

class CostAnalyzer:
    @staticmethod
    def analyze_spend(services: List[ServiceCharge], total_usd: float) -> Dict[str, Any]:
        """Ranks services, calculates percentages and concentration risk."""
        # Filter zero-cost services for ranking
        paid_services = [s for s in services if s.total_usd > 0]
        zero_cost_services = [s for s in services if s.total_usd == 0]
        
        # Sort by total_usd descending
        sorted_services = sorted(paid_services, key=lambda x: x.total_usd, reverse=True)
        
        # Calculate percentages
        for svc in sorted_services:
            if total_usd > 0:
                svc.percentage_of_total = round((svc.total_usd / total_usd) * 100, 2)
            else:
                svc.percentage_of_total = 0.0
                
        # Concentration risk
        risk = ConcentrationRisk(is_high=False)
        if sorted_services and total_usd > 0:
            top_svc = sorted_services[0]
            if top_svc.percentage_of_total > 70.0:
                risk.is_high = True
                risk.dominant_service = top_svc.service_name
                risk.dominant_percentage = top_svc.percentage_of_total
                
        return {
            "top_services": sorted_services,
            "zero_cost_services": zero_cost_services,
            "concentration_risk": risk
        }
