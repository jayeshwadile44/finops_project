import os
import json
import re
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse
import shutil

import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.utils.config import Config
from app.main import JugalFinOpsApp

router = APIRouter()
finops_app = JugalFinOpsApp()

@router.get("/health")
def health_check():
    return {"status": "ok", "app": "Jugal FinOps Web API", "connected": True}

@router.get("/results")
@router.get("/reports")
def list_reports():
    if not os.path.exists(Config.OUTPUT_DIR):
        return {"months": []}
    
    months = sorted([d for d in os.listdir(Config.OUTPUT_DIR) if os.path.isdir(os.path.join(Config.OUTPUT_DIR, d))])
    return {"months": months}

@router.get("/reports/{month}")
@router.get("/results/{month}")
def get_report(month: str):
    analysis_file = os.path.join(Config.OUTPUT_DIR, month, "analysis.json")
    if not os.path.exists(analysis_file):
        raise HTTPException(status_code=404, detail="Report not found")
    
    with open(analysis_file, 'r') as f:
        return json.load(f)

@router.get("/history")
def get_history():
    if not os.path.exists(Config.OUTPUT_DIR):
        return {"history": []}
    
    months = sorted([d for d in os.listdir(Config.OUTPUT_DIR) if os.path.isdir(os.path.join(Config.OUTPUT_DIR, d))])
    history_data = []
    
    for m in months:
        analysis_file = os.path.join(Config.OUTPUT_DIR, m, "analysis.json")
        if os.path.exists(analysis_file):
            with open(analysis_file, 'r') as f:
                data = json.load(f)
                history_data.append({
                    "month": m,
                    "total_usd": data["billing_summary"]["total_usd"],
                    "total_inr": data["billing_summary"]["total_inr"],
                    "observations": data.get("month_over_month_observations", [])
                })
    return {"history": history_data}

@router.get("/recommendations")
def get_recommendations(month: str = None):
    # If no month, fetch the latest
    months = sorted([d for d in os.listdir(Config.OUTPUT_DIR) if os.path.isdir(os.path.join(Config.OUTPUT_DIR, d))]) if os.path.exists(Config.OUTPUT_DIR) else []
    
    if not months:
        return {"recommendations": []}
        
    target_month = month if month and month in months else months[-1]
    
    analysis_file = os.path.join(Config.OUTPUT_DIR, target_month, "analysis.json")
    if os.path.exists(analysis_file):
        with open(analysis_file, 'r') as f:
            data = json.load(f)
            return {
                "month": target_month,
                "recommendations": data.get("recommendations", [])
            }
    return {"recommendations": []}

@router.get("/reports/{month}/download/{file_type}")
def download_report(month: str, file_type: str):
    file_map = {
        "json": ("analysis.json", "application/json"),
        "md": ("analysis.md", "text/markdown"),
        "pdf": ("manager_report.pdf", "application/pdf"),
        "ppt": ("manager_report.pptx", "application/vnd.openxmlformats-officedocument.presentationml.presentation")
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
async def upload_file(
    file: UploadFile = File(...),
    month: str = Form(None)
):
    if not month:
        match = re.search(r"(\d{4}-\d{2})", file.filename)
        if match:
            month = match.group(1)
        else:
            raise HTTPException(status_code=400, detail="Could not determine month from filename. Please provide it explicitly (YYYY-MM).")
            
    month_dir = os.path.join(Config.INPUT_DIR, month)
    os.makedirs(month_dir, exist_ok=True)
    
    file_path = os.path.join(month_dir, file.filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    return {"status": "success", "month": month, "message": "File uploaded. Ready for processing."}

@router.post("/process")
async def process_month(month: str = Form(...)):
    try:
        month_dir = os.path.join(Config.INPUT_DIR, month)
        if not os.path.exists(month_dir) or not any(f.endswith(".pdf") for f in os.listdir(month_dir)):
            raise HTTPException(status_code=404, detail=f"No PDF found for month {month}")

        # Clear processed cache to force re-process if user clicks process manually
        finops_app.processed_files = []
            
        finops_app.process_month(month)
        return {"status": "success", "month": month, "message": "Analysis completed successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
