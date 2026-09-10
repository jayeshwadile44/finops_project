import re
from typing import Dict, List, Any
from ..utils.logger import setup_logger

logger = setup_logger(__name__)

class BillExtractor:
    @staticmethod
    def extract_metadata(text: str) -> Dict[str, Any]:
        """Extracts billing metadata using regex."""
        metadata = {}
        
        # Regex patterns for AWS summary statements
        patterns = {
            "account_number": r"Account number:[^\d]*(\d+)",
            "statement_number": r"Statement Number:\s*(\w+)",
            "statement_date": r"Statement Date:\s*(.+?)\n",
            "billing_period": r"billing period\s+([A-Za-z]+\s+\d{1,2})\s*-\s*([A-Za-z]+\s+\d{1,2}\s*,\s*\d{4})",
            "total_usd": r"Total for this statement in USD\s*USD\s*([\d,]+\.\d{2})",
            "total_inr": r"[\d]+\s*INR\s*([\d,]+\.\d{2})",
            "conversion_rate": r"1 USD\s*=\s*([\d,]+\.\d+)\s*INR"
        }

        for key, pattern in patterns.items():
            match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
            if match:
                if key == "billing_period":
                    metadata["billing_period_start"] = match.group(1).strip()
                    metadata["billing_period_end"] = match.group(2).strip()
                else:
                    metadata[key] = match.group(1).strip()
        
        return metadata

    @staticmethod
    def extract_service_charges(text: str) -> List[Dict[str, Any]]:
        """Extracts service-wise charges from the summary table."""
        services = []
        detail_section = re.split(r"Detail\n", text, flags=re.IGNORECASE)
        if len(detail_section) < 2:
            return services
            
        lines = detail_section[1].strip().split("\n")
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            # Find lines like 'Service Name USD X.XX'
            m = re.match(r"^(.+?)\s+USD\s+([\d,]+\.\d{2})$", line)
            if m and "Total" not in m.group(1) and "Charges" not in m.group(1) and "GST" not in m.group(1):
                service_name = m.group(1).strip()
                total_usd = m.group(2)
                
                # Check next two lines for Charges and GST
                charges_usd = "0.00"
                gst_usd = "0.00"
                if i + 1 < len(lines):
                    m_charge = re.match(r"^Charges\s+USD\s+([\d,]+\.\d{2})$", lines[i+1].strip())
                    if m_charge: charges_usd = m_charge.group(1)
                if i + 2 < len(lines):
                    m_gst = re.match(r"^GST\s+USD\s+([\d,]+\.\d{2})$", lines[i+2].strip())
                    if m_gst: gst_usd = m_gst.group(1)
                    
                if m_charge and m_gst:
                    services.append({
                        "service_name": service_name,
                        "total_usd": total_usd,
                        "charges_usd": charges_usd,
                        "gst_usd": gst_usd
                    })
                    i += 2
            i += 1
                
        return services
