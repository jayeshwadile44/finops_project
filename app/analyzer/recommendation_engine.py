from typing import List
from ..models.schemas import ServiceCharge, Recommendation, ConcentrationRisk
from ..utils.logger import setup_logger

logger = setup_logger(__name__)

class RecommendationEngine:
    @staticmethod
    def generate_recommendations(
        top_services: List[ServiceCharge],
        risk: ConcentrationRisk,
        is_summary: bool = True
    ) -> List[Recommendation]:
        """Generates cost optimization recommendations."""
        recs = []

        # Mapping service names to advice
        rules = {
            "Amazon Virtual Private Cloud": {
                "title": "VPC Cost Optimization",
                "action_items": [
                    "Review NAT Gateway usage and interface endpoints.",
                    "Audit inter-AZ traffic patterns.",
                    "Cleanup unused Elastic IPs and idle VPN/Transit Gateway resources."
                ],
                "priority": "Medium"
            },
            "Amazon Elastic Compute Cloud": {
                "title": "EC2 Efficiency Review",
                "action_items": [
                    "Identify idle instances and right-size over-provisioned ones.",
                    "Implement stop-start schedules for non-production environments.",
                    "Evaluate Savings Plans or RIs for baseline workloads."
                ],
                "priority": "High"
            },
            "Amazon Simple Storage Service": {
                "title": "S3 Storage Optimization",
                "action_items": [
                    "Configure S3 Lifecycle rules to move objects to Glacier/IA.",
                    "Run S3 Storage Lens to find stale objects.",
                    "Cleanup incomplete multipart uploads."
                ],
                "priority": "Medium"
            },
            "Amazon CloudWatch": {
                "title": "CloudWatch Rationalization",
                "action_items": [
                    "Review log retention policies; reduce to required compliance minimums.",
                    "Audit unused alarms and custom metric usage."
                ],
                "priority": "Low"
            }
        }

        # Process top 3 services or dominant service
        targets = top_services[:3]
        if risk.is_high:
            targets = [s for s in top_services if s.service_name == risk.dominant_service]

        for svc in targets:
            # Fuzzy match for service name
            matched_rule = None
            for key, rule in rules.items():
                if "".join(key.lower().split()) in "".join(svc.service_name.lower().split()):
                    matched_rule = rule
                    break

            if matched_rule:
                recs.append(Recommendation(
                    service=svc.service_name,
                    title=matched_rule["title"],
                    action_items=matched_rule["action_items"],
                    priority=matched_rule["priority"]
                ))

        if is_summary:
            recs.append(Recommendation(
                service="General",
                title="Deeper Analysis Required",
                action_items=[
                    "Recommendations are directional based on statement summary.",
                    "Enable AWS Cost and Usage Report (CUR) for granular insights."
                ],
                priority="Medium"
            ))

        return recs
