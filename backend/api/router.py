import logging
import os
import re
from pathlib import Path

from decimal import Decimal
from backend.accounts import current, owner
from app.models.schemas import ServiceCharge
from app.analyzer.cost_analyzer import CostAnalyzer
from app.analyzer.recommendation_engine import RecommendationEngine
from fastapi import Depends, APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse

from app.utils.config import Config
from app.main import (CloudPulseApp, MONTH, LOCK, MAX_SIZE, InvalidStatement,
                      available, load_report)

router = APIRouter()
finops_app = CloudPulseApp()

@router.get("/health")
def health_check():
    return {"status": "ok", "app": "CloudPulse", "connected": True, "demo": os.getenv("FINOPS_DEMO") == "1"}

@router.get("/results")
@router.get("/reports")
def list_reports(user=Depends(current)):
    return {"months": visible_months(user)}


def visible_months(user):
    if user["role"] == "owner":
        return available()
    return [m for m in available() if any(s["service_name"] in user["services"]
            for s in load_report(m).get("services", []))]


def scoped_report(data, user):
    if user["role"] == "owner":
        return data
    services = [ServiceCharge(**s) for s in data.get("services", [])
                if s["service_name"] in user["services"]]
    if not services:
        raise HTTPException(404, "Report not found")
    total = sum(Decimal(str(s.total_usd)) for s in services)
    rate = Decimal(str(data["billing_summary"]["currency_conversion_rate"]))
    analysis = CostAnalyzer.analyze_spend(services, float(total))
    recommendations = []
    if user["role"] == "analyst":
        recommendations = RecommendationEngine.generate_recommendations(
            analysis["top_services"], analysis["concentration_risk"])
    return {"month": data["month"], "services": services, **analysis,
            "billing_summary": {"total_usd": float(total), "total_inr": float(round(total * rate, 2)),
                                "currency_conversion_rate": float(rate), "account_number": "Scoped"},
            "recommendations": recommendations, "month_over_month_observations": []}


def validate_month(month):
    if not MONTH.fullmatch(month):
        raise HTTPException(400, "Enter a valid billing month (YYYY-MM).")


@router.get("/reports/{month}")
@router.get("/results/{month}")
def get_report(month: str, user=Depends(current)):
    validate_month(month)
    try:
        return scoped_report(load_report(month), user)
    except FileNotFoundError:
        raise HTTPException(404, "Report not found")


@router.get("/history")
def get_history(user=Depends(current)):
    return {"history": [
        {"month": m, "total_usd": d["billing_summary"]["total_usd"],
         "total_inr": d["billing_summary"]["total_inr"],
         "observations": d.get("month_over_month_observations", [])}
        for m in visible_months(user) for d in [get_report(m, user)]
    ]}


@router.get("/recommendations")
def get_recommendations(month: str = None, user=Depends(current)):
    if user["role"] == "viewer":
        raise HTTPException(403, "Analyst access required.")
    months = visible_months(user)
    if not months and not month:
        return {"recommendations": []}
    month = month or months[-1]
    return {"month": month, "recommendations": get_report(month, user)["recommendations"]}


@router.get("/reports/{month}/download/{file_type}")
def download_report(month: str, file_type: str, user=Depends(owner)):
    validate_month(month)
    file_map = {
        "json": ("analysis.json", "application/json"),
        "md": ("analysis.md", "text/markdown"),
        "pdf": ("manager_report.pdf", "application/pdf"),
        "ppt": ("manager_presentation.pptx", "application/vnd.openxmlformats-officedocument.presentationml.presentation")
    }

    if file_type not in file_map:
        raise HTTPException(status_code=400, detail="Invalid file type")

    filename, media_type = file_map[file_type]
    file_path = os.path.join(Config.OUTPUT_DIR, month, filename)

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail=f"{filename} not found. Please ensure it was generated.")

    download_name = f"cloudpulse_{month}{os.path.splitext(filename)[1]}"
    return FileResponse(file_path, filename=download_name, media_type=media_type)

@router.post("/upload", dependencies=[Depends(owner)])
def upload_file(file: UploadFile = File(...), month: str = Form(None), analyze: bool = Form(False)):
    name = file.filename or ""
    match = re.search(r"[0-9]{4}-[0-9]{2}", name)
    month = month or (match.group() if match else "")
    validate_month(month)
    if not name.lower().endswith(".pdf") or any(c in name for c in "/\\:"):
        raise HTTPException(400, "Choose a PDF with a plain filename.")
    if file.size and file.size > MAX_SIZE:
        raise HTTPException(413, "Maximum file size is 10 MiB.")
    body = file.file.read(MAX_SIZE + 1)
    if len(body) > MAX_SIZE:
        raise HTTPException(413, "Maximum file size is 10 MiB.")
    if not body.startswith(b"%PDF-"):
        raise HTTPException(422, "Invalid PDF header.")
    with LOCK:
        directory = Path(Config.INPUT_DIR) / month
        directory.mkdir(parents=True, exist_ok=True)
        if month in available() or any(p.suffix.lower() == ".pdf" for p in directory.iterdir()):
            raise HTTPException(409, "A statement already exists for this month. Choose another month.")
        path = directory / "statement.pdf"
        with path.open("xb") as dest:
            dest.write(body)
        try:
            if analyze:
                return process_month(month)
        except Exception:
            path.unlink(missing_ok=True)
            raise
    return {"status": "success", "month": month}


@router.post("/process", dependencies=[Depends(owner)])
def process_month(month: str = Form(...)):
    validate_month(month)
    try:
        finops_app.process_month(month)
    except InvalidStatement as exc:
        raise HTTPException(422, str(exc))
    except FileNotFoundError:
        raise HTTPException(404, "Missing input PDF or required file.")
    except FileExistsError:
        raise HTTPException(409, "A report already exists for this month.")
    except Exception:
        logging.exception("Processing failed")
        raise HTTPException(500, "Report generation failed. Check the server log.")
    return {"status": "success", "month": month}
