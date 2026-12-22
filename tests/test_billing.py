from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from pptx import Presentation

from app.billing import COLUMNS, ingest, parse, records
from backend.main import app
from run import sample


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def test_demo(client):
    payload=sample()
    response=client.post("/api/upload",files={"file":("gcp.csv",payload)})
    assert response.status_code==200
    assert len(response.json()["months"])==12
    data=client.get("/api/billing?group=project").json()
    assert len(data["groups"])==4
    assert len(data["daily"])==365
    assert set(data["total"]["usage"])=={"hour","TiB","GiBy.mo","vCPU second","GiBy"}
    assert sum(r["net"] for r in data["groups"])==pytest.approx(data["total"]["net"])
    assert sum(data["drivers"]["effects"].values())==pytest.approx(data["series"][-1]["net"]-data["series"][-2]["net"])
    assert data["drivers"]["effects"]["added"]>0
    assert data["drivers"]["effects"]["removed"]<0
    assert data["drivers"]["effects"]["rate"]>0
    assert data["unallocated"]>0
    single=client.get("/api/billing?start=2026-09&end=2026-09&service=BigQuery&project=lake-analytics&region=europe-west1&team=Data&unit=TiB&sku=Analysis%20on%20demand").json()
    assert len(single["daily"])==30 and "drivers" not in single
    assert list(single["total"]["usage"])==["TiB"]
    assert single["total"]["net"]==pytest.approx(single["total"]["cost"]+single["total"]["credits"])
    assert client.get("/api/billing?start=2026-03&end=2026-01").status_code==400


def test_atomic_import(client):
    ingest(sample([1]))
    with pytest.raises(FileExistsError):
        ingest(sample([1,2]))
    assert {r["usage_date"][:7] for r in records()}=={"2026-01"}
    ingest(sample([1,2]),True)
    with pytest.raises(ValueError):
        ingest(sample([3]).replace(b"USD",b"INR"))
    assert len(client.get("/api/billing").json()["months"])==2
    assert client.post("/api/upload",files={"file":("x.pdf",b"bad")}).status_code==400


@pytest.mark.parametrize("bad",[b"OTHER",b"aws",b""])
def test_provider(bad):
    with pytest.raises(ValueError):
        parse(sample([1]).replace(b"GCP",bad))


def test_validation():
    header=','.join(COLUMNS)+'\n'
    row='GCP,2026-01-01,proj,BigQuery,Compute,us-east1,Data,TiB,USD,8,90,-10\n'
    for body in [row+row,row.replace('90','NaN'),row.replace('2026-01-01','2026-02-30')]:
        with pytest.raises(ValueError):
            parse((header+body).encode())


def test_exports(client):
    ingest(sample([11,12]))
    def fetch(kind):
        res=client.get('/api/export/'+kind+'?project=atlas-prod&group=project')
        assert res.status_code==200
        return res
    assert fetch("pdf").content.startswith(b"%PDF")
    assert "atlas-prod" in fetch("csv").text
    assert "lake-analytics" not in fetch("csv").text
    assert len(fetch("json").json()["groups"])==1
    assert len(Presentation(BytesIO(fetch("pptx").content)).slides)>0
