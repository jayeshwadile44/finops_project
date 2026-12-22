"""CloudPulse for Google Cloud. Local API and frontend launcher."""
import argparse
import calendar
import csv
import io
import math
import os
from pathlib import Path

from app.billing import COLUMNS, ingest, records, workspace

SERVICES = [
    ("Compute Engine","N2 instance core","hour",84000,.032),
    ("BigQuery","Analysis on demand","TiB",285,6.25),
    ("Cloud SQL","PostgreSQL CPU","hour",20600,.051),
    ("Cloud Storage","Standard storage","GiBy.mo",32000,.021),
    ("Cloud Run","Request CPU","vCPU second",18000000,.000024),
    ("Networking","Inter-region transfer","GiBy",15800,.021),
    ("Cloud Logging","Log ingestion","GiBy",420,.5),
]
PROJECTS = [
    ("atlas-prod","Platform","us-central1",.42),
    ("lake-analytics","Data","europe-west1",.32),
    ("shop-api","Commerce","asia-south1",.18),
    ("lab-sandbox","Unallocated","us-east1",.08),
]


def sample(months=range(1,13)):
    output=io.StringIO()
    writer=csv.writer(output)
    writer.writerow(COLUMNS)
    for m in months:
        year=2025 if m==0 else 2026
        month=m or 12
        count=calendar.monthrange(year,month)[1]
        for day in range(1,count+1):
            for i,(project,team,region,share) in enumerate(PROJECTS):
                for j,(service,sku,unit,base,price) in enumerate(SERVICES):
                    if i==3 and j==4 and m<12 or i==3 and j==6 and m==12:
                        continue
                    factor=[.71,.73,.82,.79,.91,.93,.87,.96,1.05,1.03,1.15,1.09,1.17][m]
                    if i==1 and j==1 and m==12:
                        factor*=1.7
                    quantity=round(base*share*factor*(1+.19*math.sin(day*1.7+i+j))/count,4)
                    cost=round(quantity*price*(1.08 if m==12 and j==0 else 1),6)
                    credit=round(-cost*((.14 if m==12 else .18) if j in (0,2) else .03),6)
                    writer.writerow(["GCP",f"{year}-{month:02}-{day:02}",project,service,sku,region,team,
                                     unit,"USD",quantity,cost,credit])
    return output.getvalue().encode()


if __name__=="__main__":
    import uvicorn
    parser=argparse.ArgumentParser()
    parser.add_argument("--demo",action="store_true")
    parser.add_argument("--port",type=int,default=8001)
    parser.add_argument("--import-csv",type=Path)
    parser.add_argument("--replace",action="store_true")
    args=parser.parse_args()
    os.environ["GCP_DEMO"]="1" if args.demo else "0"
    if args.import_csv:
        if args.demo:
            parser.error("Use --import-csv without --demo.")
        print(ingest(args.import_csv.read_bytes(),args.replace))
    else:
        if not Path("frontend/dist/index.html").exists():
            parser.error("Build the frontend first.")
        if args.demo:
            if not next(records(), None):
                ingest(sample())
            (workspace()/"sample-2025-12.csv").write_bytes(sample([0]))
        uvicorn.run("backend.main:app",host="127.0.0.1",port=args.port)
