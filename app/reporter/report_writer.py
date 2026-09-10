import json
import os
from tabulate import tabulate
from ..models.schemas import AnalysisReport
from ..utils.config import Config
from ..utils.logger import setup_logger

logger = setup_logger(__name__)

class ReportWriter:
    @staticmethod
    def write_json(report: AnalysisReport, output_dir: str):
        """Writes the report to a JSON file."""
        os.makedirs(output_dir, exist_ok=True)
        file_path = os.path.join(output_dir, "analysis.json")
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(report.model_dump_json(indent=2))
            logger.info(f"JSON report written to {file_path}")
        except Exception as e:
            logger.error(f"Failed to write JSON report: {e}")

    @staticmethod
    def write_markdown(report: AnalysisReport, output_dir: str):
        """Writes the report to a Markdown file."""
        os.makedirs(output_dir, exist_ok=True)
        file_path = os.path.join(output_dir, "analysis.md")
        
        md = f"# Jugal FinOps App Monthly Report - {report.month}\n\n"
        
        # Executive Summary
        md += "## Executive Summary\n"
        if report.concentration_risk.is_high:
            md += f"**CRITICAL**: High concentration risk detected in **{report.concentration_risk.dominant_service}** "
            md += f"({report.concentration_risk.dominant_percentage}% of total spend).\n\n"
        
        total = report.billing_summary.total_usd
        md += f"Total AWS spend for this period was **$ {total:,.2f}**.\n\n"
        
        # Billing Period
        md += "## Billing Information\n"
        md += f"- **Account Number**: {report.billing_summary.account_number}\n"
        md += f"- **Statement Date**: {report.billing_summary.statement_date}\n"
        md += f"- **Billing Period**: {report.billing_summary.billing_period_start} to {report.billing_summary.billing_period_end}\n"
        md += f"- **INR Equivalent**: ₹ {report.billing_summary.total_inr:,.2f} (Rate: {report.billing_summary.currency_conversion_rate})\n\n"
        
        # Top Services
        md += "## Top Services by Spend\n"
        table_data = []
        for svc in report.top_services:
            table_data.append([
                svc.service_name, 
                f"$ {svc.total_usd:,.2f}", 
                f"{svc.percentage_of_total}%"
            ])
        
        md += tabulate(table_data, headers=["Service Name", "Total USD", "% of Total"], tablefmt="github")
        md += "\n\n"
        
        # Recommendations
        md += "## Optimization Recommendations\n"
        for rec in report.recommendations:
            md += f"### {rec.title} ({rec.priority} Priority)\n"
            md += f"*Service: {rec.service}*\n"
            for item in rec.action_items:
                md += f"- [ ] {item}\n"
            md += "\n"
            
        # Observations
        if report.month_over_month_observations:
            md += "## Month-over-Month Observations\n"
            for obs in report.month_over_month_observations:
                md += f"- {obs}\n"
            md += "\n"
            
        # Confidence and Limitations
        md += "## Confidence and Limitations\n"
        md += f"- **Analysis Confidence**: {report.confidence_level.upper()}\n"
        md += "- This report is based on a **summary statement** PDF.\n"
        md += "- Recommendations are directional and should be validated in the AWS Console.\n"
        
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(md)
            logger.info(f"Markdown report written to {file_path}")
        except Exception as e:
            logger.error(f"Failed to write Markdown report: {e}")
