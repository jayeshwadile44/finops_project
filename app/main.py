"""Single-user statement pipeline, shared by the CLI and HTTP server."""
import argparse
import calendar
import json
import re
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import RLock

from app.analyzer.cost_analyzer import CostAnalyzer
from app.analyzer.history_engine import HistoryEngine
from app.analyzer.recommendation_engine import RecommendationEngine
from app.models.schemas import AnalysisReport, BillingSummary, ServiceCharge
from app.parser.bill_extractor import BillExtractor
from app.parser.pdf_reader import PDFReader
from app.reporter.report_writer import ReportWriter
from app.utils.config import Config
from generate_manager_reports import generate_reports

MONTH = re.compile(r"[1-9][0-9]{3}-(?:0[1-9]|1[0-2])")
LOCK = RLock()
MAX_SIZE = 10 * 1024 * 1024


class InvalidStatement(ValueError):
    pass


def amount(value):
    if not value or not re.fullmatch(r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)\.[0-9]+", value):
        raise InvalidStatement("Missing or invalid billing amount. Check the statement format.")
    return Decimal(value.replace(",", ""))


def extract(path, month):
    if path.stat().st_size > MAX_SIZE:
        raise InvalidStatement("PDF exceeds 10 MiB.")
    text = PDFReader.extract_text(path)
    meta = BillExtractor.extract_metadata(text)
    rows = BillExtractor.extract_service_charges(text)
    if not rows or not meta.get("account_number") or not meta.get("statement_number"):
        raise InvalidStatement("Use a readable AWS statement with a Detail section, Charges and GST (max 50 pages).")
    year, number = map(int, month.split("-"))
    end = meta.get("billing_period_end", "").replace(" ", "")
    if end.lower() != f"{calendar.month_name[number]}{calendar.monthrange(year, number)[1]},{year}".lower():
        raise InvalidStatement("Billing period does not match the selected month.")
    total = amount(meta.get("total_usd"))
    if sum(amount(row["total_usd"]) for row in rows) != total:
        raise InvalidStatement("Service costs do not match the statement total. Review the PDF.")
    services = []
    for row in rows:
        fields = {k: amount(row[k]) for k in ("charges_usd", "gst_usd", "total_usd")}
        if abs(fields["charges_usd"] + fields["gst_usd"] - fields["total_usd"]) > Decimal("0.01"):
            raise InvalidStatement("Charges and GST do not match a service total.")
        services.append(ServiceCharge(service_name=row["service_name"], **fields))
    billing = BillingSummary(
        account_number="********" + meta["account_number"][-4:],
        statement_number="Redacted", statement_date=meta.get("statement_date", ""),
        billing_period_start=meta.get("billing_period_start", ""), billing_period_end=meta["billing_period_end"],
        total_usd=total, total_inr=amount(meta.get("total_inr")),
        currency_conversion_rate=amount(meta.get("conversion_rate")),
    )
    result = CostAnalyzer.analyze_spend(services, billing.total_usd)
    return AnalysisReport(month=month, billing_summary=billing, services=services,
                          recommendations=RecommendationEngine.generate_recommendations(
                              result["top_services"], result["concentration_risk"]), **result)


def available():
    root = Path(Config.OUTPUT_DIR)
    return sorted(p.name for p in root.iterdir() if MONTH.fullmatch(p.name)
                  and (p / "analysis.json").is_file()) if root.exists() else []


def load_report(month):
    if not MONTH.fullmatch(month):
        raise InvalidStatement("Invalid month.")
    return json.loads((Path(Config.OUTPUT_DIR) / month / "analysis.json").read_text(encoding="utf8"))


class JugalFinOpsApp:
    def process_month(self, month):
        if not MONTH.fullmatch(month):
            raise InvalidStatement("Expected YYYY-MM.")
        with LOCK:
            folder = Path(Config.INPUT_DIR) / month
            files = [p for p in folder.glob("*") if p.suffix.lower() == ".pdf"]
            if not files:
                raise FileNotFoundError("No statement uploaded.")
            if len(files) != 1:
                raise InvalidStatement("Use one PDF per month in this workspace.")
            root = Path(Config.OUTPUT_DIR)
            root.mkdir(parents=True, exist_ok=True)
            target = root / month
            if target.exists():
                raise FileExistsError("This month already has a report.")
            report = extract(files[0], month)
            history = HistoryEngine()
            history.history = {"processed_months": {m: load_report(m) for m in available() if m < month}}
            report.month_over_month_observations = history.compare_month(month, report.model_dump())
            with TemporaryDirectory(dir=root) as tmp:
                stage = Path(tmp) / "artifacts"
                ReportWriter.write_json(report, stage)
                ReportWriter.write_markdown(report, stage)
                generate_reports(report.model_dump(), stage)
                stage.rename(target)
            return report


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--process-all", action="store_true")
    group.add_argument("--process-latest", action="store_true")
    group.add_argument("--process-month")
    args = parser.parse_args()
    Config.ensure_dirs()
    months = sorted(p.name for p in Path(Config.INPUT_DIR).iterdir() if MONTH.fullmatch(p.name))
    if args.process_month:
        months = [args.process_month]
    elif args.process_latest:
        months = months[-1:]
    for month in months:
        if month not in available():
            JugalFinOpsApp().process_month(month)
            print("Published", month)


if __name__ == "__main__":
    main()
