import csv
import io
import json
import os
import re
from decimal import Decimal

from fastapi import APIRouter, Depends, Form, HTTPException, Request, UploadFile, Response
from fpdf import FPDF
from pptx import Presentation
from pptx.enum.text import MSO_AUTO_SIZE

from typing import Literal
from pydantic import BaseModel, Field
from app.optimization import save_action
from app.analytics import DIMENSIONS, summarize
from app.billing import MAX_BYTES, ingest, records
from backend.accounts import current, owner

router = APIRouter()


@router.get("/health")
def health():
    return {"providers":["AWS","GCP","Azure"],"app":"CloudPulse","demo":os.getenv("MULTI_DEMO")=="1","status":"ok"}


@router.post("/upload")
def upload(file: UploadFile, replace: bool = Form(False), user=Depends(owner)):
    if not (file.filename or "").lower().endswith(".csv"):
        raise HTTPException(400, "Choose a billing export CSV.")
    try:
        return ingest(file.file.read(MAX_BYTES+1),replace)
    except FileExistsError as exc:
        raise HTTPException(409,str(exc))
    except ValueError as exc:
        raise HTTPException(422,str(exc))


def numeric(obj):
    if isinstance(obj,Decimal):
        return float(obj)
    raise TypeError


def report(request: Request, user):
    params=request.query_params
    group=params.get("group","service")
    start,end=params.get("start"),params.get("end")
    if group not in DIMENSIONS or any(v and not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])",v) for v in (start,end)):
        raise HTTPException(400,"Invalid group or date.")
    if start and end and start>end:
        raise HTTPException(400,"Start must be before or equal to end.")
    filters={k:params.get(k) for k in DIMENSIONS}
    if filters["provider"] and filters["provider"] not in ("AWS","GCP","Azure"):
        raise HTTPException(400,"Unknown provider.")
    rows=list(records(None if user["role"]=="owner" else set(user["projects"])))
    data=summarize(rows,group,start,end,filters,user["role"]!="viewer",user["username"])
    data["group"]=group
    data["filters"]={k:v for k,v in filters.items() if v}
    return data


@router.get("/billing")
def billing(request: Request,user=Depends(current)):
    return Response(json.dumps(report(request,user),default=numeric),media_type="application/json")


@router.get("/export/{kind}")
def export(kind: str,request: Request,user=Depends(owner)):
    data=report(request,user)
    for key in ("opportunities","portfolio","options"):
        data.pop(key,None)
    cur=data["currency"]
    if not data["groups"]:
        raise HTTPException(404,"No matching rows.")
    title=f"CloudPulse | {data['filters'].get('provider','All clouds')} | {data['series'][0]['name']} to {data['series'][-1]['name']}"
    lines=[f"Net {cur} {data['total']['net']:,.2f}   |   Credits {data['total']['credits']:,.2f}",
           "Filters: "+(", ".join(f"{k} = {v}" for k,v in data["filters"].items()) or "All usage"),
           "Monthly net spend"]
    lines.extend(f"{r['name']}    {r['net']:,.2f}" for r in data["series"])
    lines.append("By "+data["group"])
    lines.extend(f"{r['name']}    {r['net']:,.2f}" for r in data["groups"])
    if kind=="json":
        body=json.dumps(data,default=numeric,indent=2)
        mime="application/json"
    elif kind=="csv":
        buf=io.StringIO()
        writer=csv.writer(buf)
        writer.writerow([data["group"],"currency","cost","credits","net","usage_by_unit"])
        for r in data["groups"]:
            label=r["name"]
            if label.lstrip().startswith(("=","-","+","@")):
                label="'"+label
            writer.writerow([label,cur,r["cost"],r["credits"],r["net"],json.dumps(r["usage"],default=numeric)])
        body=buf.getvalue()
        mime="text/csv"
    elif kind=="pdf":
        pdf=FPDF()
        pdf.add_page()
        pdf.set_font("Helvetica","B",15)
        pdf.cell(0,12,title,new_x="LMARGIN",new_y="NEXT")
        pdf.set_font("Helvetica",size=11)
        for line in lines:
            pdf.multi_cell(0,7,line.encode("latin-1","replace").decode("latin-1"),new_x="LMARGIN")
        body=bytes(pdf.output())
        mime="application/pdf"
    elif kind=="pptx":
        deck=Presentation()
        for i in range(0,len(lines),7):
            slide=deck.slides.add_slide(deck.slide_layouts[1])
            slide.shapes.title.text=title
            slide.placeholders[1].text="\n".join(lines[i:i+7])
            slide.placeholders[1].text_frame.auto_size=MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
        buf=io.BytesIO()
        deck.save(buf)
        body=buf.getvalue()
        mime="application/vnd.openxmlformats-officedocument.presentationml.presentation"
    else:
        raise HTTPException(404,"Unknown format")
    return Response(body,media_type=mime,headers={"Content-Disposition":f'attachment; filename="cloudpulse-multi.{kind}"'})


class Action(BaseModel):
    item: str = Field(pattern="^[a-f0-9]{64}$")
    status: Literal["Review", "Planned", "In progress", "Done", "Dismissed"]
    target: int = Field(ge=0, le=80)
    note: str = Field(default="",max_length=500)


@router.post("/actions")
def actions(action: Action, request: Request, user=Depends(current)):
    if user["role"]=="viewer":
        raise HTTPException(403,"Analyst access required.")
    if not any(r["item"]==action.item for r in report(request,user).get("opportunities",[])):
        raise HTTPException(404,"Workload outside current scope.")
    save_action(user["username"],action)
    return {"saved":True}
