from typing import Dict, List, Any
from ..utils.logger import setup_logger

logger = setup_logger(__name__)

class Normalizer:
    @staticmethod
    def clean_float(value: Any) -> float:
        """Cleans and converts a string value to float."""
        if value is None:
            return 0.0
        if isinstance(value, (int, float)):
            return float(value)
        try:
            # Remove currency symbols and commas
            clean_val = str(value).replace("$", "").replace("₹", "").replace(",", "").strip()
            return float(clean_val)
        except (ValueError, TypeError):
            logger.warning(f"Could not normalize value to float: {value}")
            return 0.0

    @staticmethod
    def normalize_services(raw_services: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Normalizes service charges list."""
        normalized = []
        for svc in raw_services:
            normalized.append({
                "service_name": svc.get("service_name", "Unknown"),
                "total_usd": Normalizer.clean_float(svc.get("total_usd")),
                "charges_usd": Normalizer.clean_float(svc.get("charges_usd")),
                "gst_usd": Normalizer.clean_float(svc.get("gst_usd"))
            })
        return normalized
