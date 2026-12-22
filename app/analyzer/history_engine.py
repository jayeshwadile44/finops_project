import json
import os
from typing import List, Dict, Any
from ..utils.config import Config
from ..utils.logger import setup_logger

logger = setup_logger(__name__)

class HistoryEngine:
    def __init__(self):
        self.kb_path = Config.KNOWLEDGE_BASE
        self.history = self._load_history()

    def _load_history(self) -> Dict[str, Any]:
        if os.path.exists(self.kb_path):
            try:
                with open(self.kb_path, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Failed to load history: {e}")
        return {"processed_months": {}}

    def save_month_data(self, month: str, data: Dict[str, Any]):
        """Persists monthly analysis to historical memory."""
        self.history["processed_months"][month] = data
        try:
            with open(self.kb_path, 'w') as f:
                json.dump(self.history, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save history: {e}")

    def compare_month(self, current_month: str, current_data: Dict[str, Any]) -> List[str]:
        """Compares current month with previous data."""
        observations = []
        months = sorted(m for m in self.history["processed_months"] if m < current_month)

        if len(months) < 1:
            return ["First month of analysis. No historical comparison available."]

        # Find previous month
        prev_month = None
        for m in reversed(months):
            if m < current_month:
                prev_month = m
                break

        if not prev_month:
            return observations

        prev_data = self.history["processed_months"][prev_month]

        # Compare total spend
        curr_total = current_data.get("billing_summary", {}).get("total_usd", 0)
        prev_total = prev_data.get("billing_summary", {}).get("total_usd", 0)

        if prev_total > 0:
            diff = ((curr_total - prev_total) / prev_total) * 100
            if abs(diff) > 5:
                trend = "increased" if diff > 0 else "decreased"
                observations.append(f"Total spend has {trend} by {abs(diff):.2f}% compared to {prev_month}.")
            else:
                observations.append(f"Spend remains stable compared to {prev_month}.")

        # Service changes
        elif curr_total > 0:
            observations.append(f"Spend increased from zero in {prev_month} to ${curr_total:.2f}.")

        curr_services = {s["service_name"]: s["total_usd"] for s in current_data.get("top_services", [])}
        prev_services = {s["service_name"]: s["total_usd"] for s in prev_data.get("services", prev_data.get("top_services", []))}

        for svc, cost in curr_services.items():
            if svc not in prev_services:
                observations.append(f"New service detected: {svc} ($ {cost:.2f})")
            elif prev_services[svc] == 0:
                observations.append(f"First charge since {prev_month} for {svc}: ${cost:.2f}")
            elif cost > prev_services[svc] * 1.2:
                observations.append(f"Significant cost increase in {svc}: +{((cost/prev_services[svc])-1)*100:.1f}%")

        # Urgency adjustment logic
        top_curr = current_data.get("top_services", [])[0]["service_name"] if current_data.get("top_services") else None
        if top_curr:
            streak = 1
            expected = current_month
            for m in reversed(months):
                year, month = map(int, expected.split("-"))
                expected = f"{year - (month == 1):04d}-{month - 1 or 12:02d}"
                if m != expected:
                    break
                top_svcs = self.history["processed_months"][m].get("top_services", [])
                if top_svcs and top_svcs[0].get("service_name") == top_curr:
                    streak += 1
                else:
                    break
            if streak >= 3:
                observations.append(f"URGENT: {top_curr} has been the top cost for {streak} consecutive months.")

        return observations
