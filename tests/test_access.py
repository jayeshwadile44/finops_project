import base64
from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image

from app.utils.config import Config
from backend.main import app
from run import sample


def test_scopes_and_revocation(tmp_path, monkeypatch):
    monkeypatch.setattr(Config, "INPUT_DIR", str(tmp_path / "input"))
    monkeypatch.setattr(Config, "OUTPUT_DIR", str(tmp_path / "output"))
    admin, member = TestClient(app), TestClient(app)
    assert admin.post("/api/upload", files={"file": ("test-2026-04.pdf", sample(4, [160,70,45,12,75]))},
                      data={"analyze": "true"}).status_code == 200
    login = {"username": "storage", "password": "sample-only-test"}
    grant = {"role": "viewer", "services": ["Amazon Simple Storage Service"]}
    assert admin.post("/api/members", json={**login, **grant}).status_code == 409
    assert admin.post("/api/password", json={"password":"owner-test-password"}).status_code == 200
    assert member.get("/api/history").status_code == 401
    assert admin.post("/api/members", json={**login, **grant}).status_code == 200
    assert member.post("/api/login", json=login).status_code == 200
    for url in ["reports/2026-04", "results/2026-04"]:
        result = member.get("/api/" + url)
        assert result.json()["billing_summary"]["total_usd"] == 70
        assert "Elastic Compute" not in result.text
        assert result.json()["recommendations"] == []
    assert member.get("/api/history").json()["history"][0]["total_usd"] == 70
    for path in ["members","reports/2026-04/download/json","recommendations"]:
        assert member.get("/api/"+path).status_code == 403
    assert member.post("/api/process",data={"month":"2026-04"}).status_code == 403
    assert member.post("/api/me",json={"role":"owner"}).status_code == 422
    assert admin.post("/api/members/storage",json={**grant,"role":"analyst"}).status_code == 200
    assert member.get("/api/recommendations").json()["recommendations"][0]["service"] == grant["services"][0]
    assert admin.post("/api/members/storage/revoke").status_code == 200
    assert member.get("/api/me").status_code == 401


def test_profile():
    client = TestClient(app)
    photo = BytesIO()
    Image.new("RGB",(500,500)).save(photo,"PNG")
    value = "data:image/png;base64,"+base64.b64encode(photo.getvalue()).decode()
    profile = {"name":"Example", "photo":value, "links":{"GitHub":"https://github.com/example"}}
    assert client.post("/api/me",json=profile).status_code == 200
    saved = client.get("/api/me").json()["profile"]
    assert saved["name"] == "Example" and saved["photo"].startswith("data:image/jpeg")
    assert client.post("/api/me",json={"photo":"bad"}).status_code == 422
    assert client.post("/api/me",json={"links":{"Website":"javascript:alert(1)"}}).status_code == 422
    assert client.post("/api/password",json={"password":"test-only-password"}).status_code == 200
    client.post("/api/logout")
    assert client.get("/api/me").status_code == 401
    assert client.post("/api/login",json={"username":"owner","password":"test-only-password"}).status_code == 200
    assert client.get("/api/me").json()["profile"] == saved
