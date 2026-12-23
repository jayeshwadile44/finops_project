"""Local store of monthly cloud costs. One block per provider, month and source account."""
import hashlib
import json
import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

from app import edition
from app.importers import parse

load_dotenv()


def workspace():
    mode = "demo" if os.getenv("CLOUDPULSE_DEMO") == "1" else "billing"
    return Path(os.getenv("CLOUDPULSE_HOME", "runtime")) / mode


def connect():
    root = workspace()
    root.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(root / "costs.sqlite3")
    db.execute("""CREATE TABLE IF NOT EXISTS blocks (
        provider TEXT, month TEXT, source TEXT, currency TEXT, filename TEXT,
        imported TEXT, payload TEXT, meta TEXT, PRIMARY KEY(provider,month,source))""")
    db.execute("""CREATE TABLE IF NOT EXISTS actions (
        item TEXT PRIMARY KEY, status TEXT, target INTEGER, assignee TEXT,
        due TEXT, note TEXT, updated_by TEXT)""")
    return db


def ingest(payload, filename="upload.csv", replace=False, month=None):
    """Validate a billing file and publish every month in it, or nothing."""
    parsed = parse(payload, filename, month)
    groups = {}
    for row in parsed["rows"]:
        key = (row["provider"], row["usage_date"][:7], parsed["source"])
        groups.setdefault(key, []).append(row)
    currency = parsed["currency"]
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with closing(connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM blocks WHERE currency != ?", (currency,)).fetchone():
            raise ValueError(f"This file is in {currency}, but the workspace already holds another currency. "
                             "Remove those months first or use a separate workspace.")
        clashes = set()
        for provider, period, source in groups:
            for old, in db.execute("SELECT source FROM blocks WHERE provider=? AND month=?", (provider, period)):
                # A statement for another account is additive; anything else would double count.
                if old == source or not old or not source:
                    clashes.add((provider, period, old))
        if clashes and not replace:
            months = ", ".join(sorted({f"{p} {m}" for p, m, _ in clashes}))
            raise FileExistsError(f"{months} is already imported. Tick 'Replace existing months' to overwrite it.")
        db.executemany("DELETE FROM blocks WHERE provider=? AND month=? AND source=?", clashes)
        for (provider, period, source), rows in groups.items():
            db.execute("INSERT OR REPLACE INTO blocks VALUES (?,?,?,?,?,?,?,?)",
                       (provider, period, source, currency, Path(filename).name[:120], stamp,
                        json.dumps(rows), json.dumps(parsed["meta"])))
    return {"file": Path(filename).name, "format": parsed["format"], "currency": currency,
            "months": sorted({m for _, m, _ in groups}), "providers": sorted({p for p, _, _ in groups}),
            "rows": len(parsed["rows"]), "total": round(sum(float(r["cost"]) + float(r["credits"])
                                                            for r in parsed["rows"]), 2)}


def scope_name(row):
    if edition.SCOPE == "service":
        return row["service"]
    if len(edition.PROVIDERS) > 1:
        return row["provider"] + " / " + row["project"]
    return row["project"]


def records(allowed=None):
    with closing(connect()) as db:
        for payload, currency in db.execute("SELECT payload,currency FROM blocks ORDER BY month,provider").fetchall():
            for row in json.loads(payload):
                if allowed is None or scope_name(row) in allowed:
                    yield row


def project_names():
    return sorted({scope_name(r) for r in records()})


def imports():
    with closing(connect()) as db:
        out = []
        for provider, month, source, currency, filename, imported, payload in db.execute(
                "SELECT provider,month,source,currency,filename,imported,payload FROM blocks ORDER BY month DESC,provider"):
            rows = json.loads(payload)
            out.append(dict(provider=provider, month=month, source=source, currency=currency, filename=filename,
                            imported=imported, total=sum(float(r["cost"]) + float(r["credits"]) for r in rows)))
        return out


def remove(provider, month, source=""):
    with closing(connect()) as db, db:
        return db.execute("DELETE FROM blocks WHERE provider=? AND month=? AND source=?",
                          (provider, month, source)).rowcount


def actions():
    with closing(connect()) as db:
        return {r[0]: dict(status=r[1], target=r[2], assignee=r[3], due=r[4], note=r[5], updated_by=r[6])
                for r in db.execute("SELECT * FROM actions")}


def save_action(item, status, target, assignee, due, note, username):
    with closing(connect()) as db, db:
        db.execute("INSERT OR REPLACE INTO actions VALUES (?,?,?,?,?,?,?)",
                   (item, status, target, assignee, due, note, username))


def item_id(provider, project, service):
    return hashlib.sha256(json.dumps([provider, project, service]).encode()).hexdigest()
