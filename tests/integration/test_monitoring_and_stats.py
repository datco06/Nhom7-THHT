"""
Integration tests cho API thống kê và đối soát (/api/integration/statistics, /api/integration/reconcile).
"""

from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
import pytest

from backend.integration_service.database import init_db
from backend.integration_service.main import app


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    from backend.integration_service.config import settings

    monkeypatch.setattr(settings, "database_dir", str(tmp_path))
    init_db()
    yield tmp_path / "integration.db"


def test_statistics_and_reconcile_endpoints():
    with TestClient(app) as client:
        st_res = client.get("/api/integration/statistics")
        assert st_res.status_code == 200
        data = st_res.json()["data"]
        assert data["http_calls"]["total"] == 0
        assert data["http_calls"]["success_rate_percent"] == 0.0

        with patch(
            "backend.integration_service.reconciliation.reconcile_order",
            new=AsyncMock(return_value={"order_id": "ORD-1", "status": "CONSISTENT", "issues": []}),
        ):
            rec_res = client.get("/api/integration/reconcile?order_id=ORD-1")
            assert rec_res.status_code == 200
            assert rec_res.json()["data"]["status"] == "CONSISTENT"
