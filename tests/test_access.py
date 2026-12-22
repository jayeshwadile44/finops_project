import base64
from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image

from app.billing import ingest
from backend.main import app
from run import sample


def test_scopes_and_revocation(tmp_path, monkeypatch):
    admin, member = TestClient(app), TestClient(app)
    ingest(sample([10,11]))
    login = {"username": "storage", "password": "sample-only-test"}
    grant = {"role": "viewer", "projects": ["GCP / lab-sandbox"]}
    assert admin.post("/api/members", json={**login, **grant}).status_code == 409
    assert admin.post("/api/password", json={"password":"owner-test-password"}).status_code == 200
    assert member.get("/api/billing").status_code == 401
    assert admin.post("/api/members", json={**login, **grant}).status_code == 200
    assert member.post("/api/login", json=login).status_code == 200
    data = member.get("/api/billing")
    assert "atlas-prod" not in data.text
    assert data.json()["options"]["project"] == ["lab-sandbox"]
    assert "drivers" not in data.json()
    assert member.get("/api/billing?project=atlas-prod").json()["total"]["net"] == 0
    for path in ["members","export/json","export/pdf"]:
        assert member.get("/api/"+path).status_code == 403
    assert member.post("/api/upload", files={"file":("sample.csv",sample([3]))}).status_code==403
    assert member.post("/api/me",json={"role":"owner"}).status_code == 422
    assert admin.post("/api/members/storage",json={**grant,"role":"analyst"}).status_code == 200
    assert "drivers" in member.get("/api/billing").json()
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
