import io

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from pptx import Presentation

from app import billing, demo, edition
from app.importers import parse
from backend.main import app


@pytest.fixture
def client():
    demo.load()
    return TestClient(app)


def samples(tmp_path):
    demo.write_samples(tmp_path / "samples")
    return sorted((tmp_path / "samples").iterdir())


def test_each_sample_bill_imports_once(tmp_path):
    client = TestClient(app)
    files = samples(tmp_path)
    assert len(files) == len(edition.PROVIDERS)
    for path in files:
        upload = lambda **extra: client.post("/api/upload", files={"file": (path.name, path.read_bytes())}, data=extra)
        first = upload()
        assert first.status_code == 200, first.text
        assert first.json()["months"] == ["2026-12"]
        assert upload().status_code == 409
        assert upload(replace="true").status_code == 200
    listed = client.get("/api/imports").json()["imports"]
    assert {row["provider"] for row in listed} == set(edition.PROVIDERS)


def test_bad_files_are_rejected_without_saving():
    client = TestClient(app)
    for name, payload in [("a.csv", b"hello,world\n1,2\n"), ("a.pdf", b"not a pdf"), ("a.csv", b"")]:
        assert client.post("/api/upload", files={"file": (name, payload)}).status_code == 422
    assert client.get("/api/imports").json()["imports"] == []


def test_other_edition_clouds_are_refused(tmp_path):
    text = (b"usage_date,provider,project,service,sku,region,team,unit,currency,quantity,cost,credits\n"
            b"2026-01-01,Azure,p,Storage,s,r,t,GB,USD,1,5,0\n")
    if "Azure" in edition.PROVIDERS:
        assert parse(text, "x.csv")
    else:
        with pytest.raises(ValueError):
            parse(text, "x.csv")


def test_dashboard_has_six_months_and_actions(client):
    data = client.get("/api/dashboard").json()
    assert len(data["series"]) == 6 and data["end"] == "2026-11"
    assert data["kpis"]["latest"] == pytest.approx(sum(s["latest"] for s in data["services"]), abs=.1)
    assert data["actions"] and data["actions"][0]["steps"]


def test_management_and_engineering_reports(client):
    deck = client.get("/api/export/pptx?company=Test")
    assert deck.status_code == 200
    assert len(Presentation(io.BytesIO(deck.content)).slides) >= 6
    book = load_workbook(io.BytesIO(client.get("/api/export/xlsx").content))
    assert {"Summary", "Action items", "How to fix", "Monthly by service", "Cost lines"} <= set(book.sheetnames)
    for kind in ("pdf", "csv", "json"):
        assert client.get("/api/export/" + kind).status_code == 200


def test_action_progress_is_saved(client):
    item = client.get("/api/dashboard").json()["actions"][0]["item"]
    body = {"item": item, "status": "Planned", "target": 20, "assignee": "Asha", "due": "2027-01-15", "note": ""}
    assert client.post("/api/actions", json=body).status_code == 200
    data = client.get("/api/dashboard").json()
    saved = next(a for a in data["actions"] if a["item"] == item)
    assert saved["assignee"] == "Asha" and data["kpis"]["planned"] > 0


def test_viewer_sees_only_assigned_costs(client):
    member = TestClient(app)
    allowed = billing.project_names()[0]
    login = {"username": "reader", "password": "sample-only-test"}
    assert client.post("/api/password", json={"password": "owner-test-password"}).status_code == 200
    assert client.post("/api/members", json={**login, "role": "viewer", "projects": [allowed]}).status_code == 200
    assert member.get("/api/dashboard").status_code == 401
    assert member.post("/api/login", json=login).status_code == 200
    data = member.get("/api/dashboard").json()
    assert data["actions"] == []
    assert data["kpis"]["total"] < client.get("/api/dashboard").json()["kpis"]["total"]
    assert member.get("/api/export/pptx").status_code == 403
    assert member.get("/api/imports").status_code == 403
    assert member.post("/api/actions", json={"item": "0" * 64, "status": "Done", "target": 1}).status_code == 403
