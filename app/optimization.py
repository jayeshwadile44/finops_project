"""Prioritize billing reviews. No cloud resource is modified by this module."""
from collections import defaultdict
from contextlib import closing
from decimal import Decimal
from hashlib import sha256
import json

from app.billing import connect

PLAYBOOKS = [
    (("ec2","virtual machines","compute engine"), "Right-size compute",
     "Check peak CPU, memory and latency. Test a smaller instance on one noncritical workload before committing."),
    (("athena","bigquery","synapse"), "Reduce scan volume",
     "Rank queries by bytes scanned. Test partition pruning and compare scanned bytes for the same results."),
    (("rds","sql"), "Tune the database footprint",
     "Compare peak connections, CPU and IOPS with provisioned capacity. Check backup and failover needs before resizing."),
    (("storage","amazon s3"), "Review storage tiers",
     "Identify cold objects and model retrieval, retention and transition charges before changing lifecycle rules."),
    (("vpc","bandwidth","network","transfer"), "Trace data movement",
     "Rank source and destination pairs by transferred bytes. Check NAT routes, caching and regional placement."),
    (("watch","logging","monitor"), "Review telemetry volume",
     "Find duplicate log streams and high-volume debug events. Confirm retention obligations before filtering."),
    (("lambda","cloud run","functions"), "Tune serverless execution",
     "Compare duration and memory by function. Benchmark a lower allocation against latency and error targets."),
]


def category(service):
    families = ("Compute", "Analytics", "Databases", "Storage", "Networking", "Observability", "Serverless")
    for name, (words, _, _) in zip(families, PLAYBOOKS, strict=True):
        if any(w in service.lower() for w in words):
            return name
    return "Other"


def playbook(service):
    for words,title,action in PLAYBOOKS:
        if any(w in service.lower() for w in words):
            return title,action
    return "Review the largest charge", "Inspect SKU usage and rates with the owning team. Record a baseline before changing capacity."


def action_db():
    db=connect()
    db.execute("""CREATE TABLE IF NOT EXISTS actions (
        username TEXT, item TEXT, status TEXT, target INTEGER, note TEXT,
        PRIMARY KEY(username,item))""")
    return db


def save_action(username, action):
    with closing(action_db()) as db, db:
        db.execute("INSERT OR REPLACE INTO actions VALUES (?,?,?,?,?)",
                   (username,action.item,action.status,action.target,action.note))


def opportunities(current, previous, username):
    def spend(rows):
        totals=defaultdict(Decimal)
        for row in rows:
            key=tuple(row[k] for k in ("provider","project","service","team","sku","region","unit"))
            totals[key]+=Decimal(row["cost"])+Decimal(row["credits"])
        return totals

    with closing(action_db()) as db:
        saved={item:(state,target,note) for item,state,target,note in db.execute(
            "SELECT item,status,target,note FROM actions WHERE username=?", (username,))}
    before=spend(previous)
    items=[]
    for key,cost in spend(current).items():
        if cost<=0:
            continue
        item=sha256(json.dumps(key).encode()).hexdigest()
        status,target,note=saved.get(item,("Review",10,""))
        provider,project,service,team,sku,region,unit=key
        title,action=playbook(service)
        items.append(dict(item=item,provider=provider,project=project,service=service,team=team,sku=sku,
                          region=region,unit=unit,cost=cost,previous=before.get(key),title=title,action=action,
                          status=status,target=target,note=note))
    return sorted(items,key=lambda r:r["cost"],reverse=True)
