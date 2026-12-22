"""
Integration tests for the FastAPI backend API endpoints.
Uses httpx.AsyncClient + pytest-asyncio for async test execution.

Run with:
    pytest tests/test_api.py -v
"""
import json
import os
import shutil
import tempfile
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from unittest.mock import patch, MagicMock


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def temp_dirs():
    """
    Create temporary INPUT_DIR and OUTPUT_DIR so tests are fully isolated
    from any real data on disk.
    """
    tmp_root = tempfile.mkdtemp()
    input_dir = os.path.join(tmp_root, "input")
    output_dir = os.path.join(tmp_root, "output")
    os.makedirs(input_dir, exist_ok=True)
    os.makedirs(output_dir, exist_ok=True)
    yield input_dir, output_dir
    shutil.rmtree(tmp_root, ignore_errors=True)


@pytest.fixture
def sample_analysis(temp_dirs):
    """
    Writes a minimal analysis.json for month 2025-03 so report-read
    endpoints have something to serve.
    """
    _, output_dir = temp_dirs
    month = "2025-03"
    month_dir = os.path.join(output_dir, month)
    os.makedirs(month_dir, exist_ok=True)
    data = {
        "month": month,
        "billing_summary": {"total_usd": 500.0, "total_inr": 41500.0},
        "top_services": [{"service_name": "Amazon EC2", "total_usd": 400.0}],
        "recommendations": [{"service": "Amazon EC2", "title": "EC2 Efficiency", "action_items": [], "priority": "High"}],
        "month_over_month_observations": ["Stable spend."]
    }
    with open(os.path.join(month_dir, "analysis.json"), "w") as f:
        json.dump(data, f)
    return month, output_dir, data


@pytest_asyncio.fixture
async def client(temp_dirs, sample_analysis):
    """
    Async HTTP client pointing at the FastAPI app with Config patched
    so it uses our temp directories.
    """
    input_dir, output_dir = temp_dirs

    with patch("app.utils.config.Config.INPUT_DIR", input_dir), \
         patch("app.utils.config.Config.OUTPUT_DIR", output_dir), \
         patch("backend.api.router.Config.INPUT_DIR", input_dir), \
         patch("backend.api.router.Config.OUTPUT_DIR", output_dir), \
         patch("app.analyzer.history_engine.Config.KNOWLEDGE_BASE", os.path.join(output_dir, "kb.json")), \
         patch("backend.api.router.finops_app", MagicMock()):

        from backend.main import app as fastapi_app
        transport = ASGITransport(app=fastapi_app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_health_check(client):
    response = await client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["connected"] is True
    assert body["app"] == "CloudPulse"


# ---------------------------------------------------------------------------
# /api/reports  (list)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_list_reports_returns_months(client, sample_analysis):
    month, *_ = sample_analysis
    response = await client.get("/api/reports")
    assert response.status_code == 200
    months = response.json()["months"]
    assert month in months


@pytest.mark.asyncio
async def test_list_reports_empty_when_no_output_dir(temp_dirs):
    """When OUTPUT_DIR doesn't exist, endpoint returns empty list."""
    input_dir, output_dir = temp_dirs
    non_existent = os.path.join(output_dir, "does_not_exist")

    with patch("backend.api.router.Config.OUTPUT_DIR", non_existent), \
         patch("backend.api.router.finops_app", MagicMock()):
        from backend.main import app as fastapi_app
        transport = ASGITransport(app=fastapi_app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/api/reports")
    assert response.status_code == 200
    assert response.json()["months"] == []


# ---------------------------------------------------------------------------
# /api/reports/{month}  (single report)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_get_report_returns_analysis_data(client, sample_analysis):
    month, _, expected = sample_analysis
    response = await client.get(f"/api/reports/{month}")
    assert response.status_code == 200
    body = response.json()
    assert body["month"] == month
    assert body["billing_summary"]["total_usd"] == 500.0


@pytest.mark.asyncio
async def test_get_report_404_for_missing_month(client):
    response = await client.get("/api/reports/1999-01")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


# ---------------------------------------------------------------------------
# /api/history
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_get_history_returns_month_data(client, sample_analysis):
    month, *_ = sample_analysis
    response = await client.get("/api/history")
    assert response.status_code == 200
    history = response.json()["history"]
    assert len(history) >= 1
    entry = next((h for h in history if h["month"] == month), None)
    assert entry is not None
    assert entry["total_usd"] == 500.0


# ---------------------------------------------------------------------------
# /api/recommendations
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_get_recommendations_returns_data(client, sample_analysis):
    month, *_ = sample_analysis
    response = await client.get("/api/recommendations")
    assert response.status_code == 200
    body = response.json()
    assert body["month"] == month
    assert isinstance(body["recommendations"], list)
    assert len(body["recommendations"]) > 0


@pytest.mark.asyncio
async def test_get_recommendations_with_month_param(client, sample_analysis):
    month, *_ = sample_analysis
    response = await client.get(f"/api/recommendations?month={month}")
    assert response.status_code == 200
    assert response.json()["month"] == month


# ---------------------------------------------------------------------------
# /api/upload
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_upload_file_success(client, temp_dirs):
    input_dir, _ = temp_dirs
    fake_pdf_content = b"%PDF-1.7 fake content"
    files = {"file": ("statement_2025-05.pdf", fake_pdf_content, "application/pdf")}
    data = {"month": "2025-05"}
    response = await client.post("/api/upload", files=files, data=data)
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"
    assert body["month"] == "2025-05"


@pytest.mark.asyncio
async def test_upload_file_month_inferred_from_filename(client, temp_dirs):
    fake_pdf_content = b"%PDF-1.7 fake content"
    files = {"file": ("aws_statement_2025-06.pdf", fake_pdf_content, "application/pdf")}
    response = await client.post("/api/upload", files=files)
    assert response.status_code == 200
    assert response.json()["month"] == "2025-06"


@pytest.mark.asyncio
async def test_upload_file_fails_without_month_and_no_date_in_filename(client):
    fake_pdf_content = b"%PDF-1.7 fake content"
    files = {"file": ("myfile.pdf", fake_pdf_content, "application/pdf")}
    response = await client.post("/api/upload", files=files)
    assert response.status_code == 400
    assert "month" in response.json()["detail"].lower()


# ---------------------------------------------------------------------------
# /api/reports/{month}/download/{file_type}
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_download_invalid_file_type_returns_400(client, sample_analysis):
    month, *_ = sample_analysis
    response = await client.get(f"/api/reports/{month}/download/exe")
    assert response.status_code == 400
    assert "Invalid file type" in response.json()["detail"]


@pytest.mark.asyncio
async def test_download_missing_file_returns_404(client, sample_analysis):
    month, *_ = sample_analysis
    # analysis.json exists but manager_report.pdf does not
    response = await client.get(f"/api/reports/{month}/download/pdf")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_download_json_file_success(client, sample_analysis):
    month, output_dir, _ = sample_analysis
    response = await client.get(f"/api/reports/{month}/download/json")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
