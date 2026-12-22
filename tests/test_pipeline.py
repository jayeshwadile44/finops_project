from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from pptx import Presentation

from app.parser.bill_extractor import BillExtractor
from app.utils.config import Config
from backend.main import app
from run import sample


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.delenv("FINOPS_PASSWORD", raising=False)
    monkeypatch.setattr(Config, "INPUT_DIR", str(tmp_path / "input"))
    monkeypatch.setattr(Config, "OUTPUT_DIR", str(tmp_path / "output"))
    monkeypatch.setattr(Config, "KNOWLEDGE_BASE", str(tmp_path / "kb.json"))
    return TestClient(app)


def upload(client, content, month="2026-04"):
    return client.post("/api/upload", data={"month": month, "analyze": "true"},
                       files={"file": ("statement.pdf", content, "application/pdf")})


def test_publish(client):
    body = sample(4, [160, 70, 45, 12, 75])
    assert upload(client, body).status_code == 200
    assert upload(client, body).status_code == 409
    url = "/api/reports/2026-04"
    report = client.get(url).json()
    assert report["billing_summary"]["total_usd"] == 362
    assert report["billing_summary"]["account_number"].startswith("****")
    assert report["top_services"][0]["total_usd"] == 160
    assert report["recommendations"][0]["action_items"]
    assert client.get(url + "/download/json").json() == report
    assert b"362.00" in client.get(url + "/download/md").content
    assert client.get(url + "/download/pdf").content.startswith(b"%PDF")
    assert len(Presentation(BytesIO(client.get(url + "/download/ppt").content)).slides) >= 3


def test_invalid_document_allows_retry(client):
    assert upload(client, b"%PDF-1.7 invalid").status_code == 422
    assert client.get("/api/reports").json()["months"] == []
    assert upload(client, sample(4, [0, 0, 0, 0, 0])).status_code == 200


def test_invalid_inputs(client):
    assert upload(client, b"invalid").status_code == 422
    assert upload(client, b"invalid", "2026-13").status_code == 400
    assert upload(client, sample(3, [1]*5)).status_code == 422
    assert client.post("/api/process", data={"month": "2026-04"}).status_code == 404


def test_password(client, monkeypatch):
    monkeypatch.setenv("FINOPS_PASSWORD", "test-only")
    assert client.get("/api/history").status_code == 401
    assert client.get("/api/history", auth=("finops", "test-only")).status_code == 200


@pytest.mark.parametrize("suffix", ["", "\nCharges USD 1.00"])
def test_truncated(suffix):
    assert BillExtractor.extract_service_charges("Detail\nEC2 USD 1.00" + suffix) == []
