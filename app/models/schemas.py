from typing import List, Optional
from pydantic import BaseModel, Field

class BillingSummary(BaseModel):
    account_number: str = ""
    statement_number: str = ""
    statement_date: str = ""
    billing_period_start: str = ""
    billing_period_end: str = ""
    total_usd: float = 0.0
    total_inr: float = 0.0
    currency_conversion_rate: float = 0.0

class ServiceCharge(BaseModel):
    service_name: str
    total_usd: float = 0.0
    charges_usd: float = 0.0
    gst_usd: float = 0.0
    percentage_of_total: float = 0.0

class ConcentrationRisk(BaseModel):
    is_high: bool = False
    dominant_service: str = ""
    dominant_percentage: float = 0.0

class Recommendation(BaseModel):
    service: str
    title: str
    action_items: List[str]
    priority: str  # High, Medium, Low

class HistoricalObservation(BaseModel):
    month: str
    observation: str
    change_type: str  # Increasing, Decreasing, New, Recurring

class AnalysisReport(BaseModel):
    app_name: str = "Jugal FinOps App"
    month: str
    document_type: str = "aws_statement_summary"
    confidence_level: str = "medium"
    billing_summary: BillingSummary
    services: List[ServiceCharge] = []
    top_services: List[ServiceCharge] = []
    zero_cost_services: List[ServiceCharge] = []
    concentration_risk: ConcentrationRisk
    recommendations: List[Recommendation] = []
    month_over_month_observations: List[str] = []
    learning_notes: List[str] = []
    limitations: List[str] = []
