import logging
import os
import re
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse

from app.utils.config import Config
from app.main import (JugalFinOpsApp, MONTH, LOCK, MAX_SIZE, InvalidStatement,
                      available, load_report)

router = APIRouter()
finops_app = JugalFinOpsApp()

@router.get("/health")
def health_check():
    return {"status": "ok", "app": "Jugal FinOps Web API", "connected": True, "demo": os.getenv("FINOPS_DEMO") == "1"}

@router.get("/results")
@router.get("/reports")
def list_reports():
    return {"months": available()}


def validate_month(month):
    if not MONTH.fullmatch(month):
        raise HTTPException(400, "Enter a valid billing month (YYYY-MM).")


@router.get("/reports/{month}")
@router.get("/results/{month}")
def get_report(month: str):
    validate_month(month)
    try:
        return load_report(month)
    except FileNotFoundError:
        raise HTTPException(404, "Report not found")


@router.get("/history")
def get_history():
    return {"history": [
        {"month": m, "total_usd": d["billing_summary"]["total_usd"],
         "total_inr": d["billing_summary"]["total_inr"],
         "observations": d.get("month_over_month_observations", [])}
        for m in available() for d in [load_report(m)]
    ]}


@router.get("/recommendations")
def get_recommendations(month: str = None):
    months = available()
    if not months and not month:
        return {"recommendations": []}
    month = month or months[-1]
    return {"month": month, "recommendations": get_report(month)["recommendations"]}


@router.get("/reports/{month}/download/{file_type}")
def download_report(month: str, file_type: str):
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

    download_name = f"aws_finops_{month}{os.path.splitext(filename)[1]}"
    return FileResponse(file_path, filename=download_name, media_type=media_type)

@router.post("/upload")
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


@router.post("/process")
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
