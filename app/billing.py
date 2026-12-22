"""Validated multi-cloud usage-day exports, published one complete month at a time."""
import csv
import io
import json
import os
import re
import sqlite3
from contextlib import closing
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from dotenv import load_dotenv
from app.focus import normalize

load_dotenv()
COLUMNS = "provider usage_date project service sku region team unit currency quantity cost credits".split()
MAX_BYTES = 10 * 1024 * 1024


def workspace():
    mode = "demo" if os.getenv("MULTI_DEMO") == "1" else "billing"
    return Path(os.getenv("MULTI_HOME", "runtime")) / mode


def parse(payload):
    if len(payload) > MAX_BYTES:
        raise ValueError("Maximum upload size is 10 MiB.")
    try:
        reader = csv.DictReader(io.StringIO(payload.decode("utf-8-sig")), strict=True)
        if sorted(reader.fieldnames or []) != sorted(COLUMNS):
            reader = normalize(reader)
        rows, keys, currencies = [], set(), set()
        for line, row in enumerate(reader, 2):
            if line > 50001:
                raise ValueError("Split this export into files of up to 50,000 rows by month.")
            if None in row or any(not v or not v.strip() or len(v)>512 for v in row.values()):
                raise ValueError(f"Missing or oversized field on row {line}.")
            if row["provider"] not in ("AWS","GCP","Azure") or not re.fullmatch("[A-Z]{3}", row["currency"]):
                raise ValueError(f"Expected AWS, GCP or Azure and a three-letter currency on row {line}.")
            try:
                day = date.fromisoformat(row["usage_date"])
                if day.isoformat() != row["usage_date"]:
                    raise ValueError
                for name in ("cost", "credits", "quantity"):
                    value = Decimal(row[name])
                    if not value.is_finite() or abs(value) > 10**15 or value.as_tuple().exponent < -18:
                        raise ValueError
                    row[name] = str(value)
            except (InvalidOperation, ValueError):
                raise ValueError(f"Invalid date or number on row {line}.")
            key = tuple(row[k] for k in COLUMNS[:8])
            if key in keys:
                raise ValueError(f"Duplicate daily combination on row {line}. Aggregate daily first.")
            keys.add(key)
            currencies.add(row["currency"])
            rows.append(row)
        if not rows or len(currencies) != 1:
            raise ValueError("Provide at least one row and exactly one currency.")
        return rows
    except (UnicodeDecodeError, csv.Error) as exc:
        raise ValueError("Expected a UTF-8 CSV with a header.") from exc


def connect():
    root = workspace()
    root.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(root / "billing.sqlite3")
    db.execute("CREATE TABLE IF NOT EXISTS months (provider TEXT, month TEXT, currency TEXT, payload TEXT, PRIMARY KEY(provider,month))")
    return db


def ingest(payload, replace=False):
    rows = parse(payload)
    groups = {}
    for row in rows:
        groups.setdefault((row["provider"],row["usage_date"][:7]), []).append(row)
    currency = rows[0]["currency"]
    with closing(connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM months WHERE currency != ?", (currency,)).fetchone():
            raise ValueError("Currency differs from the existing workspace.")
        existing = set(db.execute("SELECT provider,month FROM months"))
        if not replace and existing.intersection(groups):
            raise FileExistsError("Provider and month already imported. Confirm replacement of complete months to continue.")
        for (provider,month), items in groups.items():
            db.execute("INSERT OR REPLACE INTO months VALUES (?,?,?,?)", (provider,month,currency,json.dumps(items)))
    return {"months": sorted({m for _,m in groups}), "providers":sorted({p for p,_ in groups}), "rows":len(rows), "currency":currency}


def records(projects=None):
    with closing(connect()) as db:
        for payload, in db.execute("SELECT payload FROM months ORDER BY month"):
            for row in json.loads(payload):
                if projects is None or scope_name(row) in projects:
                    yield row


def scope_name(row):
    return row["provider"] + " / " + row["project"]


def project_names():
    return sorted({scope_name(r) for r in records()})
