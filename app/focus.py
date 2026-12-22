"""Convert a subset of FinOps FOCUS CSV columns to daily CloudPulse rows."""
import json
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

ALIASES = {
    "aws":"AWS", "amazon web services":"AWS", "amazon web services, inc.":"AWS",
    "azure":"Azure", "microsoft azure":"Azure",
    "gcp":"GCP", "google cloud":"GCP", "google cloud platform":"GCP",
}
REQUIRED = {"ChargePeriodStart","BillingCurrency","BilledCost","ServiceName","ChargeCategory"}


def normalize(reader):
    headers = set(reader.fieldnames or [])
    if not REQUIRED <= headers or not headers.intersection({"ProviderName","ServiceProviderName"}):
        raise ValueError("Use the CloudPulse template or a supported FOCUS CSV.")
    groups = {}
    for line, raw in enumerate(reader,2):
        if line > 50001 or None in raw:
            raise ValueError("Invalid CSV or more than 50,000 source rows.")
        def field(key, default=""):
            return (raw.get(key) or "").strip() or default
        name = field("ProviderName") or field("ServiceProviderName")
        provider = ALIASES.get(name.casefold())
        if not provider:
            raise ValueError(f"Unsupported provider on row {line}.")
        try:
            t = datetime.fromisoformat(field("ChargePeriodStart").replace(" UTC","+00:00"))
            day = (t.astimezone(timezone.utc) if t.tzinfo else t).date().isoformat()
            billed = Decimal(field("BilledCost"))
            qty = Decimal(field("ConsumedQuantity","0"))
            if not all(n.is_finite() and abs(n)<=10**15 and n.as_tuple().exponent>=-18 for n in [billed,qty]):
                raise ValueError
        except (ValueError, InvalidOperation):
            raise ValueError(f"Invalid FOCUS date or amount on row {line}.")
        tags={}
        try:
            tags=json.loads(field("Tags","{}"))
        except ValueError:
            pass
        team=tags.get("team") if isinstance(tags,dict) else None
        info=dict(provider=provider, usage_date=day,
                  project=field("SubAccountId") or field("BillingAccountId","Unallocated"),
                  service=field("ServiceName","Other"), sku=field("SkuId") or field("ChargeDescription","Other"),
                  region=field("RegionId") or field("RegionName","global"),
                  team=str(team or "Unallocated"), unit=field("ConsumedUnit","unknown"),
                  currency=field("BillingCurrency"))
        item=groups.setdefault(tuple(info.values()),{**info,"cost":Decimal(0),"credits":Decimal(0),"quantity":Decimal(0)})
        credit=field("ChargeCategory").lower()=="credit"
        item["credits" if credit else "cost"]+=billed
        if not credit:
            item["quantity"]+=qty
    for item in groups.values():
        yield {k:str(v) for k,v in item.items()}
