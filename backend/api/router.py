import json
import os
import re
from typing import Literal

from fastapi import APIRouter, Depends, Form, HTTPException, Request, Response, UploadFile
from pydantic import BaseModel, Field

from app import billing, edition, reports
from app.analytics import FILTERS, analyze
from app.importers import MAX_BYTES
from backend.accounts import current, owner

router = APIRouter()
MONTH = re.compile(r"[0-9]{4}-(0[1-9]|1[0-2])")


@router.get("/health")
def health():
    return {"app": "CloudPulse", "edition": edition.ID, "title": edition.TITLE, "providers": edition.PROVIDERS,
            "accent": edition.ACCENT, "demo": os.getenv("CLOUDPULSE_DEMO") == "1", "status": "ok"}


@router.post("/upload")
def upload(file: UploadFile, replace: bool = Form(False), month: str = Form(""), user=Depends(owner)):
    try:
        return billing.ingest(file.file.read(MAX_BYTES + 1), file.filename or "upload", replace, month or None)
    except FileExistsError as exc:
        raise HTTPException(409, str(exc))
    except ValueError as exc:
        raise HTTPException(422, str(exc))


@router.get("/imports")
def imports(user=Depends(owner)):
    return {"imports": billing.imports()}


class Removal(BaseModel):
    provider: str
    month: str
    source: str = ""


@router.post("/imports/remove")
def remove(data: Removal, user=Depends(owner)):
    if not billing.remove(data.provider, data.month, data.source):
        raise HTTPException(404, "That month is not imported.")
    return {"ok": True}


def build(request: Request, user):
    params = request.query_params
    try:
        window = int(params.get("window", 6))
        budget = float(params.get("budget") or 0)
    except ValueError:
        raise HTTPException(400, "Invalid window or budget.")
    end = params.get("end") or None
    if not 1 <= window <= 36 or not 0 <= budget <= 1e15 or (end and not MONTH.fullmatch(end)):
        raise HTTPException(400, "Invalid window, budget or month.")
    rows = list(billing.records(None if user["role"] == "owner" else set(user["projects"])))
    currency = rows[0]["currency"] if rows else "USD"
    data = analyze(rows, billing.actions(), end, window, {k: params.get(k) for k in FILTERS},
                   user["role"] != "viewer", budget, currency)
    return data, rows


@router.get("/dashboard")
def dashboard(request: Request, user=Depends(current)):
    return build(request, user)[0]


TYPES = {"pptx": ("application/vnd.openxmlformats-officedocument.presentationml.presentation", "management-review"),
         "xlsx": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "engineering-actions"),
         "pdf": ("application/pdf", "summary"), "csv": ("text/csv", "services"), "json": ("application/json", "data")}


@router.get("/export/{kind}")
def export(kind: str, request: Request, user=Depends(owner)):
    if kind not in TYPES:
        raise HTTPException(404, "Unknown format")
    data, rows = build(request, user)
    if data["empty"]:
        raise HTTPException(404, "No costs match this selection.")
    company = request.query_params.get("company", "")[:80]
    note = request.query_params.get("note", "")[:300]
    clean = lambda s: "".join(c for c in s if c == "\n" or c.isprintable())
    company, note = clean(company), clean(note)
    if kind == "pptx":
        body = reports.presentation(data, company, note, edition.TITLE)
    elif kind == "xlsx":
        body = reports.workbook(data, rows, company, edition.TITLE)
    elif kind == "pdf":
        body = reports.pdf(data, company)
    elif kind == "csv":
        body = reports.csv_file(data)
    else:
        body = json.dumps(data, indent=2)
    mime, name = TYPES[kind]
    filename = f"cloudpulse-{edition.ID}-{name}-{data['end']}.{kind}"
    return Response(body, media_type=mime, headers={"Content-Disposition": f'attachment; filename="{filename}"'})


class Action(BaseModel):
    item: str = Field(pattern="^[a-f0-9]{64}$")
    status: Literal["Open", "Planned", "In progress", "Done", "Dismissed"]
    target: int = Field(ge=0, le=80)
    assignee: str = Field(default="", max_length=80)
    due: str = Field(default="", pattern=r"^(\d{4}-\d{2}-\d{2})?$")
    note: str = Field(default="", max_length=500)


@router.post("/actions")
def actions(action: Action, request: Request, user=Depends(current)):
    if user["role"] == "viewer":
        raise HTTPException(403, "Analyst access required.")
    if not any(a["item"] == action.item for a in build(request, user)[0].get("actions", [])):
        raise HTTPException(404, "That action is outside your current view.")
    billing.save_action(action.item, action.status, action.target, action.assignee, action.due, action.note, user["username"])
    return {"saved": True}
