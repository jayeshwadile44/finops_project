# tests/conftest.py
# ---------------------------------------------------------------------------
# Shared fixtures and pytest configuration for the CloudPulse test suite.
# ---------------------------------------------------------------------------
import sys
import os

# Ensure the project root is on sys.path so all `app.*` imports resolve
# correctly when running `pytest` from any working directory.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import pytest


@pytest.fixture(autouse=True)
def isolate_login(monkeypatch, tmp_path):
    monkeypatch.setenv("CLOUDPULSE_DB", str(tmp_path / "accounts.sqlite3"))
    monkeypatch.delenv("FINOPS_PASSWORD", raising=False)
    monkeypatch.setenv("MULTI_HOME",str(tmp_path))
