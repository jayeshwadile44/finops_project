"""CloudPulse Multicloud. Local API and frontend launcher."""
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


CLOUDS = {
    "GCP": (SERVICES, PROJECTS),
    "AWS": ([
        ("Amazon EC2","m6i.large","hour",39000,.096),
        ("Amazon Athena","Data scanned","TiB",215,5),
        ("Amazon RDS","PostgreSQL instance","hour",8000,.18),
        ("Amazon S3","Standard storage","GB-month",52000,.023),
        ("AWS Lambda","Compute duration","GB-second",23000000,.000016),
        ("Amazon VPC","NAT processing","GB",13500,.045),
        ("CloudWatch","Log ingestion","GB",640,.5),
    ], [("core-prod","Platform","us-east-1",.45),("warehouse","Data","eu-west-1",.22),
        ("store-api","Commerce","ap-south-1",.2),("dev-sandbox","Unallocated","us-west-2",.13)]),
    "Azure": ([
        ("Virtual Machines","D4s v5","hour",11000,.192),
        ("Azure Synapse","SQL data processed","TiB",110,5),
        ("Azure SQL Database","General purpose","vCore-hour",11800,.15),
        ("Blob Storage","Hot tier","GB-month",40500,.018),
        ("Azure Functions","Consumption","GB-second",15000000,.000016),
        ("Bandwidth","Data transfer","GB",9100,.07),
        ("Azure Monitor","Logs","GB",230,2.5),
    ], [("central-prod","Platform","eastus",.37),("bi-services","Data","westeurope",.28),
        ("payments","Commerce","centralindia",.25),("test-lab","Unallocated","westus",.10)])
}


def sample(months=range(1,13), provider="GCP"):
    services,projects=CLOUDS[provider]
    output=io.StringIO()
    writer=csv.writer(output)
    writer.writerow(COLUMNS)
    for m in months:
        year=2025 if m==0 else 2026
        month=m or 12
        count=calendar.monthrange(year,month)[1]
        for day in range(1,count+1):
            for i,(project,team,region,share) in enumerate(projects):
                for j,(service,sku,unit,base,price) in enumerate(services):
                    if i==3 and j==4 and m<12 or i==3 and j==6 and m==12:
                        continue
                    factor=[.71,.73,.82,.79,.91,.93,.87,.96,1.05,1.03,1.15,1.09,1.17][m]
                    if i==1 and j==1 and m==12:
                        factor*=1.7
                    if provider=="AWS":
                        factor*=1.05+0.13*math.sin(m)
                        if m==12 and j==5:
                            factor*=2.5
                    elif provider=="Azure":
                        factor*=.86+.12*math.cos(m)
                        if j==6 and m>=11:
                            factor*=1.7
                    quantity=round(base*share*factor*(1+.19*math.sin(day*1.7+i+j))/count,4)
                    cost=round(quantity*price*(1.08 if m==12 and j==0 else 1),6)
                    credit=round(-cost*((.14 if m==12 else .18) if j in (0,2) else .03),6)
                    writer.writerow([provider,f"{year}-{month:02}-{day:02}",project,service,sku,region,team,
                                     unit,"USD",quantity,cost,credit])
    return output.getvalue().encode()


if __name__=="__main__":
    import uvicorn
    parser=argparse.ArgumentParser()
    parser.add_argument("--demo",action="store_true")
    parser.add_argument("--port",type=int,default=8002)
    parser.add_argument("--import-csv",type=Path)
    parser.add_argument("--replace",action="store_true")
    args=parser.parse_args()
    os.environ["MULTI_DEMO"]="1" if args.demo else "0"
    if args.import_csv:
        if args.demo:
            parser.error("Use --import-csv without --demo.")
        print(ingest(args.import_csv.read_bytes(),args.replace))
    else:
        if not Path("frontend/dist/index.html").exists():
            parser.error("Build the frontend first.")
        if args.demo:
            if not next(records(), None):
                for provider in CLOUDS:
                    ingest(sample(provider=provider))
            (workspace()/"sample-2025-12.csv").write_bytes(sample([0]))
        uvicorn.run("backend.main:app",host="127.0.0.1",port=args.port)
