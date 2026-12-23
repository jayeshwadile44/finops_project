import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest


@pytest.fixture(autouse=True)
def isolated_workspace(monkeypatch, tmp_path):
    monkeypatch.setenv("CLOUDPULSE_HOME", str(tmp_path))
    monkeypatch.setenv("CLOUDPULSE_DB", str(tmp_path / "accounts.sqlite3"))
    monkeypatch.setenv("CLOUDPULSE_DEMO", "0")
    monkeypatch.delenv("FINOPS_PASSWORD", raising=False)
