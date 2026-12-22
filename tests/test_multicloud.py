from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from app.billing import ingest, records
from backend.main import app
from run import CLOUDS, sample


@pytest.fixture
def client():
    for provider in CLOUDS:
        ingest(sample([11,12],provider))
    return TestClient(app)


def test_switching_and_family_totals(client):
    all_data=client.get("/api/billing").json()
    net=0
    for provider in CLOUDS:
        report=client.get("/api/billing",params={"provider":provider}).json()
        assert [provider]==report["options"]["provider"]
        assert all(a["provider"]==provider for a in report["opportunities"])
        net+=report["total"]["net"]
    assert net==pytest.approx(all_data["total"]["net"])
    assert net==pytest.approx(sum(sum(r["clouds"].values()) for r in all_data["families"]))
    compute=client.get("/api/billing?provider=Azure&family=Compute").json()
    assert [r["name"] for r in compute["services"]]==["Virtual Machines"]
    assert client.get("/api/billing?provider=Unknown").status_code==400


def test_action_is_saved_and_private(client):
    path="/api/billing?provider=AWS"
    action=client.get(path).json()["opportunities"][0]
    payload={"item":action["item"],"target":18,"status":"Planned","note":"Private review"}
    assert client.post("/api/actions?provider=Azure",json=payload).status_code==404
    assert client.post("/api/actions?provider=AWS",json=payload).status_code==200
    assert client.get(path).json()["opportunities"][0]["target"]==18
    export=client.get("/api/export/json?provider=AWS").text
    assert "Private review" not in export and "Azure" not in export
    assert client.post("/api/actions",json={**payload,"target":101}).status_code==422


def test_provider_month_replacement(client):
    ingest(sample([11],"Azure"),replace=True)
    assert len({(r["provider"],r["usage_date"][:7]) for r in records()})==6


def test_focus_and_scoped_names():
    data=b"""ProviderName,ChargePeriodStart,BillingCurrency,ServiceName,SubAccountId,ChargeCategory,ConsumedQuantity,ConsumedUnit,BilledCost
Amazon Web Services,2026-03-05,USD,Amazon EC2,shared,Usage,1,hour,10.50
Amazon Web Services,2026-03-05,USD,Amazon EC2,shared,Credit,0,hour,-2
Microsoft Azure,2026-03-05,USD,Virtual Machines,shared,Usage,3,hour,15
Google Cloud,2026-03-05,USD,Compute Engine,shared,Usage,7,hour,11
"""
    ingest(data)
    admin=TestClient(app)
    assert admin.get("/api/billing").json()["total"]["net"]==34.5
    assert admin.post("/api/password",json={"password":"owner-password-test"}).is_success
    login={"username":"tester","password":"viewer-password-test"}
    assert admin.post("/api/members",json={**login,"projects":["AWS / shared"],"role":"viewer"}).is_success
    viewer=TestClient(app)
    assert viewer.post("/api/login",json=login).is_success
    result=viewer.get("/api/billing").json()
    assert result["total"]["net"]==8.5
    assert result["options"]["provider"]==["AWS"]
    assert "opportunities" not in result
    assert viewer.get("/api/billing?provider=Azure").json()["groups"]==[]
    assert viewer.post("/api/actions",json={"item":"a"*64,"target":25,"status":"Planned"}).status_code==403



@pytest.mark.parametrize("sample_file",["sample-focus.csv","sample-daily.csv"])
def test_readme_examples(sample_file):
    ingest((Path(__file__).resolve().parents[1]/sample_file).read_bytes())
    assert TestClient(app).get("/api/billing").json()["total"]["net"]==470
