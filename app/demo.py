"""Fictional bills. Eight months to November 2026, plus December files to try the upload page with."""
import calendar
import csv
import io
import math

from fpdf import FPDF

from app import edition
from app.billing import ingest
from app.importers import COLUMNS

MONTHS = [f"2026-{m:02d}" for m in range(4, 12)]
# service, sku, unit, monthly base USD
SERVICES = {
    "AWS": [("Amazon Elastic Compute Cloud", "m6i.large", "hour", 3900), ("Amazon Relational Database Service", "PostgreSQL", "hour", 1550),
            ("Amazon Simple Storage Service", "Standard storage", "GB-month", 1200), ("AWS Lambda", "Duration", "GB-second", 420),
            ("Amazon Virtual Private Cloud", "NAT and public IPv4", "GB", 610), ("AmazonCloudWatch", "Log ingestion", "GB", 320),
            ("Amazon Athena", "Data scanned", "TiB", 780)],
    "GCP": [("Compute Engine", "N2 instance core", "hour", 2900), ("BigQuery", "Analysis on demand", "TiB", 1750),
            ("Cloud SQL", "PostgreSQL CPU", "hour", 1050), ("Cloud Storage", "Standard storage", "GiBy.mo", 690),
            ("Cloud Run", "Request CPU", "vCPU-second", 430), ("Networking", "Inter-region transfer", "GiBy", 340),
            ("Cloud Logging", "Log ingestion", "GiBy", 210)],
    "Azure": [("Virtual Machines", "D4s v5", "hour", 2100), ("SQL Database", "General purpose", "vCore-hour", 1600),
              ("Azure Synapse Analytics", "Data processed", "TiB", 560), ("Storage", "Hot tier", "GB-month", 720),
              ("Functions", "Consumption", "GB-second", 240), ("Bandwidth", "Data transfer", "GB", 610),
              ("Azure Monitor", "Logs", "GB", 540)],
}
SCOPES = {"AWS": [("core-prod", "Platform", "us-east-1", .5), ("warehouse", "Data", "eu-west-1", .3), ("dev-sandbox", "Unallocated", "us-west-2", .2)],
          "GCP": [("atlas-prod", "Platform", "us-central1", .48), ("lake-analytics", "Data", "europe-west1", .34), ("lab-sandbox", "Unallocated", "asia-south1", .18)],
          "Azure": [("central-prod", "Platform", "eastus", .52), ("bi-services", "Data", "westeurope", .3), ("test-lab", "Unallocated", "centralindia", .18)]}
GROWTH = [.82, .85, .90, .88, .94, .97, 1.0, 1.12, 1.08]


def amount(provider, month_index, service_index, share):
    value = SERVICES[provider][service_index][3] * share * GROWTH[month_index] * (1 + .04 * math.sin(month_index * 1.7 + service_index))
    # One visible spike in the latest month, one steadily growing service.
    if month_index >= 7 and service_index == (1 if provider == "GCP" else 4):
        value *= 1.75
    if service_index == len(SERVICES[provider]) - 1:
        value *= 1 + .07 * month_index
    return value


def daily_csv(provider, month_index, month):
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(COLUMNS)
    year, number = map(int, month.split("-"))
    days = calendar.monthrange(year, number)[1]
    for day in range(1, days + 1):
        wobble = 1 + .12 * math.sin(day * .9)
        for project, team, region, share in SCOPES[provider]:
            for j, (service, sku, unit, _) in enumerate(SERVICES[provider]):
                cost = round(amount(provider, month_index, j, share) / days * wobble, 4)
                writer.writerow([provider, f"{month}-{day:02d}", project, service, sku, region, team, unit, "USD",
                                 round(cost * 3, 3), cost, round(-cost * (.08 if j == 0 else .02), 4)])
    return out.getvalue().encode()


def aws_bill(month_index, month, account="000000000000"):
    """A statement laid out the way the AWS bill parser reads it."""
    year, number = map(int, month.split("-"))
    name, days = calendar.month_name[number], calendar.monthrange(year, number)[1]
    costs = [(s[0].replace("AmazonCloudWatch", "AmazonCloudWatch"), round(amount("AWS", month_index, j, 1), 2))
             for j, s in enumerate(SERVICES["AWS"])]
    total = sum(c for _, c in costs)
    doc = FPDF()
    doc.add_page()
    doc.set_font("Helvetica", size=11)
    lines = ["Synthetic AWS statement for demonstration only", f"Account number: {account}",
             f"Statement Number: DEMO{month.replace('-', '')}", f"Statement Date: {name} {days}, {year}",
             f"billing period {name} 1 - {name} {days}, {year}", f"Total for this statement in USD USD {total:.2f}",
             f"000 INR {total * 85:,.2f}", "1 USD = 85.00 INR", "Detail"]
    for service, cost in costs:
        base = round(cost / 1.18, 2)
        lines += [f"{service} USD {cost:.2f}", f"Charges USD {base:.2f}", f"GST USD {cost - base:.2f}"]
    for line in lines:
        doc.cell(0, 7, line, new_x="LMARGIN", new_y="NEXT")
    return bytes(doc.output())


def gcp_cost_table(month_index, month):
    out = io.StringIO()
    writer = csv.writer(out)
    year, number = map(int, month.split("-"))
    days = calendar.monthrange(year, number)[1]
    writer.writerow(["Invoice number", "DEMO-" + month])
    writer.writerow(["Currency", "USD"])
    writer.writerow([])
    writer.writerow(["Project name", "Service description", "SKU description", "Credit type", "Cost type",
                     "Usage start date", "Usage end date", "Usage amount", "Usage unit", "Cost ($)"])
    for project, _, _, share in SCOPES["GCP"]:
        for j, (service, sku, unit, _) in enumerate(SERVICES["GCP"]):
            cost = amount("GCP", month_index, j, share)
            writer.writerow([project, service, sku, "", "Usage", f"{month}-01", f"{month}-{days}", round(cost * 3, 2), unit, round(cost, 2)])
            if j == 0:
                writer.writerow([project, service, sku, "Sustained use discount", "Usage", f"{month}-01", f"{month}-{days}", "", "", round(-cost * .08, 2)])
    return out.getvalue().encode()


def azure_usage(month_index, month):
    out = io.StringIO()
    writer = csv.writer(out)
    year, number = map(int, month.split("-"))
    writer.writerow(["Date", "SubscriptionName", "MeterCategory", "MeterName", "ResourceLocation", "Quantity",
                     "UnitOfMeasure", "CostInBillingCurrency", "BillingCurrencyCode", "Tags"])
    for project, team, region, share in SCOPES["Azure"]:
        for j, (service, sku, unit, _) in enumerate(SERVICES["Azure"]):
            cost = amount("Azure", month_index, j, share)
            writer.writerow([f"{number:02d}/01/{year}", project, service, sku, region, round(cost * 3, 2), unit,
                             round(cost, 2), "USD", f'"team": "{team}"'])
    return out.getvalue().encode()


def load():
    for i, month in enumerate(MONTHS):
        for provider in edition.PROVIDERS:
            if edition.ID == "aws":
                ingest(aws_bill(i, month), f"aws-{month}.pdf")
            else:
                ingest(daily_csv(provider, i, month), f"{provider.lower()}-{month}.csv")


def write_samples(folder):
    folder.mkdir(parents=True, exist_ok=True)
    makers = {"AWS": ("aws-bill-2026-12.pdf", aws_bill), "GCP": ("gcp-cost-table-2026-12.csv", gcp_cost_table),
              "Azure": ("azure-usage-2026-12.csv", azure_usage)}
    for provider in edition.PROVIDERS:
        name, maker = makers[provider]
        (folder / name).write_bytes(maker(8, "2026-12"))
