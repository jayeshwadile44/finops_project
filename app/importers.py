"""Turn the files people can actually download from a cloud console into daily cost rows.

Supported: AWS bill PDF, AWS Cost Explorer CSV, Google Cloud Cost table or Reports CSV,
Azure cost and usage details CSV, FinOps FOCUS CSV and the CloudPulse daily CSV.
"""
import calendar
import csv
import io
import json
import re
import tempfile
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

from app import edition
from app.parser.bill_extractor import BillExtractor
from app.parser.pdf_reader import PDFReader

COLUMNS = "provider usage_date project service sku region team unit currency quantity cost credits".split()
MAX_BYTES = 25 * 1024 * 1024
MAX_ROWS = 200_000
ZERO = Decimal(0)
SYMBOLS = {"$": "USD", "₹": "INR", "€": "EUR", "£": "GBP", "¥": "JPY"}


def number(value, where="amount"):
    text = str(value if value is not None else "").strip().replace(",", "")
    if text in ("", "-", "—"):
        return ZERO
    negative = text.startswith("(") and text.endswith(")")
    text = re.sub(r"[()$₹€£¥\s]", "", text)
    try:
        result = Decimal(text)
    except InvalidOperation:
        raise ValueError(f"Could not read a number on {where}: '{str(value)[:30]}'.")
    if not result.is_finite() or abs(result) > 10**15:
        raise ValueError(f"Number out of range on {where}.")
    return -result if negative else result


def day_of(value, where, month_first=True):
    text = str(value or "").strip().replace(" UTC", "+00:00")
    if re.fullmatch(r"\d{4}-\d{2}", text):
        text += "-01"
    try:
        stamp = datetime.fromisoformat(text)
        return (stamp.astimezone(timezone.utc) if stamp.tzinfo else stamp).date().isoformat()
    except ValueError:
        pass
    formats = ["%m/%d/%Y", "%d-%m-%Y", "%d/%m/%Y", "%b %d, %Y", "%d %b %Y"]
    if not month_first:
        formats[0], formats[2] = formats[2], formats[0]
    for fmt in formats:
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            continue
    raise ValueError(f"Invalid date on {where}: '{text[:30]}'.")


class Rows:
    """Aggregate source lines into one row per day and workload."""

    def __init__(self):
        self.items = {}

    def add(self, provider, day, project, service, sku="Total", region="global", team="Unallocated",
            unit="unknown", currency="USD", quantity=ZERO, cost=ZERO, credits=ZERO):
        clean = lambda v, d: (str(v or "").strip() or d)[:200]
        key = (provider, day, clean(project, "Unallocated"), clean(service, "Other"), clean(sku, "Other"),
               clean(region, "global"), clean(team, "Unallocated"), clean(unit, "unknown"),
               clean(currency, "USD").upper())
        total = self.items.setdefault(key, [ZERO, ZERO, ZERO])
        total[0] += quantity
        total[1] += cost
        total[2] += credits
        if len(self.items) > MAX_ROWS:
            raise ValueError("Too many distinct rows. Upload one month at a time.")

    def result(self):
        return [dict(zip(COLUMNS, key + tuple(str(v) for v in values))) for key, values in self.items.items()]


def team_from(tags):
    text = (tags or "").strip()
    if not text:
        return "Unallocated"
    if not text.startswith("{"):
        text = "{" + text + "}"
    try:
        data = json.loads(text)
    except ValueError:
        return "Unallocated"
    lowered = {str(k).lower(): v for k, v in data.items()} if isinstance(data, dict) else {}
    return str(lowered.get("team") or lowered.get("costcenter") or "Unallocated")


# ---------------------------------------------------------------- AWS bill PDF
def aws_pdf(payload):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "bill.pdf"
        path.write_bytes(payload)
        text = PDFReader.extract_text(str(path))
    meta = BillExtractor.extract_metadata(text)
    services = BillExtractor.extract_service_charges(text)
    if not services or not meta.get("billing_period_end"):
        raise ValueError("This PDF is not a readable AWS bill. It needs selectable text, a billing period and "
                         "a Detail section with Charges and GST (maximum 50 pages).")
    try:
        end = datetime.strptime(re.sub(r"\s*,\s*", ", ", meta["billing_period_end"]), "%B %d, %Y").date()
    except ValueError:
        raise ValueError("Could not read the billing period on this bill.")
    if end.day != calendar.monthrange(end.year, end.month)[1]:
        raise ValueError("This bill covers only part of a month. Upload the final monthly bill.")
    total = number(meta.get("total_usd"), "the bill total")
    if sum(number(s["total_usd"]) for s in services) != total:
        raise ValueError("Service costs do not add up to the bill total, so nothing was imported.")
    account = "AWS account " + meta.get("account_number", "unknown")[-4:]
    rows = Rows()
    gst = ZERO
    for s in services:
        gst += number(s["gst_usd"])
        rows.add("AWS", end.replace(day=1).isoformat(), account, s["service_name"], cost=number(s["total_usd"]))
    info = {"gst": str(gst)}
    if meta.get("conversion_rate"):
        info.update(inr_rate=str(number(meta["conversion_rate"])), inr_total=str(number(meta.get("total_inr"))))
    return dict(rows=rows.result(), format="AWS bill (PDF)", source=account, meta=info)


# ---------------------------------------------------------------- CSV formats
def read_table(payload):
    try:
        text = payload.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("Save the file as UTF-8 CSV and try again.")
    try:
        lines = list(csv.reader(io.StringIO(text), strict=True))
    except csv.Error:
        raise ValueError("This is not a well-formed CSV file.")
    known = ("usage_date", "ChargePeriodStart", "Service description", "MeterCategory", "meterCategory",
             "Service", "CostInBillingCurrency", "costInBillingCurrency")
    # Cloud consoles put invoice details above the real header.
    for index, line in enumerate(lines[:40]):
        cells = [c.strip() for c in line]
        if len(cells) >= 2 and any(c in known for c in cells):
            body = []
            for n, values in enumerate(lines[index + 1:], index + 2):
                if not any(v.strip() for v in values):
                    continue
                if len(values) > len(cells):
                    raise ValueError(f"Row {n} has more values than the header.")
                body.append((n, dict(zip(cells, [v.strip() for v in values] + [""] * (len(cells) - len(values))))))
            if not body:
                raise ValueError("The file has a header but no cost rows.")
            return lines[:index], cells, body
    raise ValueError("Unrecognised file. Upload an AWS bill PDF, a Google Cloud Cost table CSV, "
                     "an Azure cost details CSV or a FOCUS CSV.")


def pick(headers, *names):
    lower = {h.lower(): h for h in headers}
    return next((lower[n.lower()] for n in names if n.lower() in lower), None)


def daily_csv(headers, body):
    rows = Rows()
    for line, r in body:
        where = f"row {line}"
        if r["provider"] not in ("AWS", "GCP", "Azure"):
            raise ValueError(f"Provider must be AWS, GCP or Azure ({where}).")
        if not re.fullmatch("[A-Z]{3}", r["currency"]):
            raise ValueError(f"Currency must be a three-letter code ({where}).")
        rows.add(r["provider"], day_of(r["usage_date"], where), r["project"], r["service"], r["sku"], r["region"],
                 r["team"], r["unit"], r["currency"], number(r["quantity"], where), number(r["cost"], where),
                 number(r["credits"], where))
    return dict(rows=rows.result(), format="CloudPulse daily CSV", source="", meta={})


def focus_csv(headers, body):
    names = {"aws": "AWS", "amazon web services": "AWS", "amazon web services, inc.": "AWS", "azure": "Azure",
             "microsoft": "Azure", "microsoft azure": "Azure", "gcp": "GCP", "google": "GCP",
             "google cloud": "GCP", "google cloud platform": "GCP"}
    rows = Rows()
    for line, r in body:
        where = f"row {line}"
        provider = names.get((r.get("ProviderName") or r.get("ServiceProviderName") or "").casefold())
        if not provider:
            raise ValueError(f"Unsupported provider on {where}.")
        credit = r.get("ChargeCategory", "").lower() == "credit"
        billed = number(r.get("BilledCost"), where)
        rows.add(provider, day_of(r.get("ChargePeriodStart"), where),
                 r.get("SubAccountName") or r.get("SubAccountId") or r.get("BillingAccountId"), r.get("ServiceName"),
                 r.get("SkuId") or r.get("ChargeDescription"), r.get("RegionId") or r.get("RegionName"),
                 team_from(r.get("Tags")), r.get("ConsumedUnit"), r.get("BillingCurrency"),
                 ZERO if credit else number(r.get("ConsumedQuantity"), where),
                 ZERO if credit else billed, billed if credit else ZERO)
    return dict(rows=rows.result(), format="FOCUS CSV", source="", meta={})


def gcp_csv(preamble, headers, body, month):
    def amount_column(*stems):
        for stem in stems:
            for h in headers:
                if re.fullmatch(re.escape(stem) + r"(\s*\(.{1,5}\))?", h, re.I):
                    return h
    cost_col = amount_column("Unrounded cost", "Cost", "Usage cost")
    subtotal_col = amount_column("Unrounded subtotal", "Subtotal")
    if not (cost_col or subtotal_col):
        raise ValueError("Add the Cost column to the Google Cloud table, then download the CSV again.")
    currency = None
    sample_header = cost_col or subtotal_col
    found = re.search(r"\((.{1,5})\)", sample_header)
    if found:
        currency = SYMBOLS.get(found[1], found[1] if re.fullmatch("[A-Z]{3}", found[1]) else None)
    for line in preamble:
        cells = [c.strip() for c in line]
        for i, cell in enumerate(cells[:-1]):
            if cell.lower() == "currency" and re.fullmatch("[A-Z]{3}", cells[i + 1]):
                currency = cells[i + 1]
    currency_col = pick(headers, "Currency", "Currency code")
    start_col = pick(headers, "Usage start date", "Invoice month", "Month", "Date")
    if not start_col and not month:
        raise ValueError("This Google Cloud file has no usage dates. Choose its billing month under "
                         "'Month for files without dates' and upload again.")
    team_col = pick(headers, "Label", "Labels", "Team")
    rows = Rows()
    for line, r in body:
        where = f"row {line}"
        kind = r.get(pick(headers, "Cost type") or "", "")
        service = r.get("Service description", "")
        if kind.lower() == "total" or (not service and kind.lower() != "tax"):
            continue
        gross = number(r.get(cost_col), where) if cost_col else number(r.get(subtotal_col), where)
        credit = ZERO
        if r.get(pick(headers, "Credit type") or "", ""):
            credit, gross = gross, ZERO
        elif cost_col and subtotal_col and r.get(subtotal_col):
            credit = number(r.get(subtotal_col), where) - gross
        day = day_of(r[start_col], where) if start_col and r.get(start_col) else (day_of(month, where) if month else None)
        if not day:
            raise ValueError(f"Missing usage date on {where}. Choose the billing month and upload again.")
        label = r.get(team_col or "", "")
        team = label.split(":", 1)[1] if label.lower().startswith("team:") else (label if team_col and team_col.lower() == "team" else "")
        rows.add("GCP", day, r.get(pick(headers, "Project name") or "") or r.get(pick(headers, "Project ID") or ""),
                 service or "Tax", r.get("SKU description") or "Total", r.get(pick(headers, "Region", "Location") or ""),
                 team, r.get(pick(headers, "Usage unit") or ""), r.get(currency_col or "") or currency or "USD",
                 number(r.get(pick(headers, "Usage amount") or ""), where), gross, credit)
    result = rows.result()
    if not result:
        raise ValueError("No cost rows found in this Google Cloud file.")
    return dict(rows=result, format="Google Cloud cost CSV", source="", meta={})


def azure_csv(headers, body):
    cost_col = pick(headers, "CostInBillingCurrency", "PreTaxCost", "Cost")
    date_col = pick(headers, "Date", "UsageDate", "UsageDateTime", "BillingMonth")
    service_col = pick(headers, "MeterCategory", "ServiceName", "ConsumedService")
    if not (cost_col and date_col and service_col):
        raise ValueError("Use the Azure cost and usage details CSV: it needs Date, MeterCategory and a cost column.")
    cols = {k: pick(headers, *v) for k, v in {
        "project": ("SubscriptionName", "Subscription Name", "SubscriptionId"),
        "sku": ("MeterName", "MeterSubCategory", "ProductName"), "region": ("ResourceLocation", "Location"),
        "unit": ("UnitOfMeasure",), "qty": ("Quantity", "UsageQuantity"), "tags": ("Tags",),
        "currency": ("BillingCurrencyCode", "BillingCurrency", "Currency")}.items()}
    # 13/01 can only be day-first; otherwise follow Azure's month-first default.
    month_first = not any((m := re.match(r"(\d{1,2})[/]", r.get(date_col, ""))) and int(m[1]) > 12 for _, r in body)
    get = lambda r, k: r.get(cols[k]) if cols[k] else ""
    rows = Rows()
    for line, r in body:
        where = f"row {line}"
        rows.add("Azure", day_of(r.get(date_col), where, month_first), get(r, "project"), r.get(service_col),
                 get(r, "sku"), get(r, "region"), team_from(get(r, "tags")), get(r, "unit"),
                 get(r, "currency") or "USD", number(get(r, "qty"), where), number(r.get(cost_col), where))
    return dict(rows=rows.result(), format="Azure cost details CSV", source="", meta={})


def aws_explorer_csv(headers, body):
    services = [h for h in headers[1:] if not h.lower().startswith("total")]
    rows = Rows()
    for line, r in body:
        if not re.match(r"\d{4}-\d{2}", r.get("Service", "")):
            continue
        for column in services:
            value = number(r.get(column), f"row {line}")
            if value:
                name = re.sub(r"\s*\([^()]{1,5}\)\s*$", "", column)
                rows.add("AWS", day_of(r["Service"], f"row {line}"), "AWS Cost Explorer", name, cost=value)
    result = rows.result()
    if not result:
        raise ValueError("No dated cost rows found in this Cost Explorer file.")
    return dict(rows=result, format="AWS Cost Explorer CSV", source="", meta={})


def parse(payload, filename="upload.csv", month=None):
    if len(payload) > MAX_BYTES:
        raise ValueError("Maximum upload size is 25 MiB.")
    if not payload:
        raise ValueError("The file is empty.")
    if month and not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month):
        raise ValueError("Month must look like 2026-11.")
    if payload[:5] == b"%PDF-":
        if "AWS" not in edition.PROVIDERS:
            raise ValueError("This edition reads Google Cloud CSV files. PDF upload is for AWS bills.")
        result = aws_pdf(payload)
    elif filename.lower().endswith(".csv"):
        preamble, headers, body = read_table(payload)
        if set(COLUMNS) <= set(headers):
            result = daily_csv(headers, body)
        elif "ChargePeriodStart" in headers:
            result = focus_csv(headers, body)
        elif "Service description" in headers:
            result = gcp_csv(preamble, headers, body, month)
        elif pick(headers, "MeterCategory", "CostInBillingCurrency"):
            result = azure_csv(headers, body)
        elif headers[0] == "Service":
            result = aws_explorer_csv(headers, body)
        else:
            raise ValueError("Unrecognised CSV columns.")
    else:
        raise ValueError("Upload a .pdf or .csv billing file.")
    providers = {r["provider"] for r in result["rows"]}
    if not providers <= set(edition.PROVIDERS):
        raise ValueError(f"This is the {edition.TITLE} edition. It cannot import {', '.join(sorted(providers))} "
                         "data. Use the multicloud edition for that.")
    currencies = {r["currency"] for r in result["rows"]}
    if len(currencies) != 1:
        raise ValueError("One file must use one currency.")
    result["currency"] = currencies.pop()
    return result
