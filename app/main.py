import argparse
import os
import sys
import json
from typing import List

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.utils.config import Config
from app.utils.logger import setup_logger
from app.parser.pdf_reader import PDFReader
from app.parser.bill_extractor import BillExtractor
from app.parser.normalizer import Normalizer
from app.analyzer.cost_analyzer import CostAnalyzer
from app.analyzer.recommendation_engine import RecommendationEngine
from app.analyzer.history_engine import HistoryEngine
from app.reporter.report_writer import ReportWriter
from app.models.schemas import BillingSummary, ServiceCharge, AnalysisReport

logger = setup_logger("JugalFinOps")

class JugalFinOpsApp:
    def __init__(self):
        Config.ensure_dirs()
        self.history = HistoryEngine()
        self.processed_files = self._load_processed_log()

    def _load_processed_log(self) -> List[str]:
        if os.path.exists(Config.PROCESSED_LOG):
            try:
                with open(Config.PROCESSED_LOG, 'r') as f:
                    return json.load(f)
            except:
                pass
        return []

    def _save_processed_log(self):
        with open(Config.PROCESSED_LOG, 'w') as f:
            json.dump(self.processed_files, f)

    def process_month(self, month_str: str):
        """Processes a single month directory."""
        month_dir = os.path.join(Config.INPUT_DIR, month_str)
        if not os.path.exists(month_dir):
            logger.error(f"Directory for month {month_str} not found: {month_dir}")
            return

        # Look for PDF
        bill_files = [f for f in os.listdir(month_dir) if f.endswith(".pdf")]
        if not bill_files:
            logger.warning(f"No PDF found in {month_dir}")
            return

        for bill_file in bill_files:
            pdf_path = os.path.join(month_dir, bill_file)
            if pdf_path in self.processed_files:
                logger.info(f"Skipping already processed file: {bill_file}")
                continue

            logger.info(f"Processing {bill_file}...")
            
            # 1. Extract Text
            raw_text = PDFReader.extract_text(pdf_path)
            if not raw_text:
                continue

            # 2. Extract Data
            raw_metadata = BillExtractor.extract_metadata(raw_text)
            raw_services = BillExtractor.extract_service_charges(raw_text)

            # 3. Normalize
            billing_summary = BillingSummary(
                account_number=raw_metadata.get("account_number", ""),
                statement_number=raw_metadata.get("statement_number", ""),
                statement_date=raw_metadata.get("statement_date", ""),
                billing_period_start=raw_metadata.get("billing_period_start", ""),
                billing_period_end=raw_metadata.get("billing_period_end", ""),
                total_usd=Normalizer.clean_float(raw_metadata.get("total_usd")),
                total_inr=Normalizer.clean_float(raw_metadata.get("total_inr")),
                currency_conversion_rate=Normalizer.clean_float(raw_metadata.get("conversion_rate"))
            )
            
            normalized_services = [ServiceCharge(**s) for s in Normalizer.normalize_services(raw_services)]

            # 4. Analyze
            analysis_results = CostAnalyzer.analyze_spend(normalized_services, billing_summary.total_usd)
            
            recs = RecommendationEngine.generate_recommendations(
                analysis_results["top_services"],
                analysis_results["concentration_risk"]
            )

            # 5. Build Report
            report = AnalysisReport(
                month=month_str,
                billing_summary=billing_summary,
                services=normalized_services,
                top_services=analysis_results["top_services"],
                zero_cost_services=analysis_results["zero_cost_services"],
                concentration_risk=analysis_results["concentration_risk"],
                recommendations=recs
            )

            # 6. History Comparison
            observations = self.history.compare_month(month_str, report.model_dump())
            report.month_over_month_observations = observations

            # 7. Write Outputs
            output_dir = os.path.join(Config.OUTPUT_DIR, month_str)
            ReportWriter.write_json(report, output_dir)
            ReportWriter.write_markdown(report, output_dir)

            # 8. Save State
            self.history.save_month_data(month_str, report.model_dump())
            self.processed_files.append(pdf_path)
            self._save_processed_log()
            
            logger.info(f"Successfully processed {month_str}")

    def run(self):
        parser = argparse.ArgumentParser(description="Jugal FinOps App CLI")
        group = parser.add_mutually_exclusive_group(required=True)
        group.add_argument("--process-latest", action="store_true", help="Process the latest available month")
        group.add_argument("--process-month", type=str, help="Process a specific month (YYYY-MM)")
        group.add_argument("--process-all", action="store_true", help="Process all available months in order")

        args = parser.parse_args()

        if not os.path.exists(Config.INPUT_DIR):
            logger.error(f"Input directory not found: {Config.INPUT_DIR}")
            return

        months = sorted([d for d in os.listdir(Config.INPUT_DIR) if os.path.isdir(os.path.join(Config.INPUT_DIR, d))])
        
        if not months:
            logger.warning("No month folders found in input directory.")
            return

        if args.process_latest:
            self.process_month(months[-1])
        elif args.process_month:
            self.process_month(args.process_month)
        elif args.process_all:
            for month in months:
                self.process_month(month)

if __name__ == "__main__":
    app = JugalFinOpsApp()
    app.run()
