"""
Integration tests cho Integration Service Public API Gateway (/api/...).
Kiểm tra:
- Health/Ready endpoints
- Dashboard endpoints (/api/dashboard/summary, /api/dashboard/recent-orders, /api/dashboard/services-status)
- Integration observability endpoints (/api/integration/logs, /api/integration/workflows, /api/integration/workflows/recover)
"""

from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
import pytest

from backend.integration_service.database import init_db
from backend.integration_service.main import app


@pytest.fixture(autouse=True)
def temp_integration_db(tmp_path, monkeypatch):
    from backend.integration_service.config import settings

    monkeypatch.setattr(settings, "database_dir", str(tmp_path))
    init_db()
    yield tmp_path / "integration.db"


def test_health_and_ready():
    with TestClient(app) as client:
        res = client.get("/health")
        assert res.status_code == 200
        assert res.json()["status"] == "running"

        ready = client.get("/ready")
        assert ready.status_code == 200
        assert ready.json()["status"] == "ready"


def test_integration_logs_and_workflows_endpoints():
    with TestClient(app) as client:
        logs_res = client.get("/api/integration/logs")
        assert logs_res.status_code == 200
        assert logs_res.json()["success"] is True
        assert logs_res.json()["data"]["items"] == []
        assert logs_res.json()["data"]["pagination"]["page"] == 1

        wf_res = client.get("/api/integration/workflows")
        assert wf_res.status_code == 200
        assert wf_res.json()["success"] is True
        assert wf_res.json()["data"]["items"] == []
        assert wf_res.json()["data"]["pagination"]["page"] == 1

        rec_res = client.post("/api/integration/workflows/recover")
        assert rec_res.status_code == 200
        assert rec_res.json()["data"]["recovered_count"] == 0


def test_dashboard_summary_and_services_status():
    mock_summary = {
        "total_orders": 5,
        "total_revenue": 10000000.0,
        "low_stock_products": 1,
        "unpaid_invoices": 2,
    }
    mock_status = {
        "sales_service": "healthy",
        "inventory_service": "healthy",
        "invoice_service": "healthy",
        "payment_service": "healthy",
    }

    with (
        patch(
            "backend.integration_service.services.get_dashboard_summary",
            new=AsyncMock(return_value=mock_summary),
        ),
        patch(
            "backend.integration_service.services.get_services_status",
            new=AsyncMock(return_value=mock_status),
        ),
    ):
        with TestClient(app) as client:
            res = client.get("/api/dashboard/summary")
            assert res.status_code == 200
            assert res.json()["data"]["total_orders"] == 5

            st_res = client.get("/api/dashboard/services-status")
            assert st_res.status_code == 200
            assert st_res.json()["data"]["sales_service"] == "healthy"


def test_inventory_gateway_uses_public_paths_and_internal_stock_endpoints():
    response_body = {"success": True, "message": "OK", "data": {"items": []}}
    with patch(
        "backend.integration_service.routes.call_service",
        new=AsyncMock(return_value=response_body),
    ) as call_service:
        with TestClient(app) as client:
            movements = client.get("/api/inventory/movements?page=2&page_size=5")
            imported = client.post(
                "/api/inventory/import",
                json={
                    "product_id": "SP001",
                    "quantity": 3,
                    "operation_id": "IMPORT-TEST-001",
                    "reason": "Gateway test",
                },
            )

    assert movements.status_code == 200
    assert imported.status_code == 200
    assert call_service.await_args_list[0].kwargs["endpoint"] == "/internal/stock/movements"
    assert call_service.await_args_list[0].kwargs["params"] == {"page": "2", "page_size": "5"}
    assert call_service.await_args_list[1].kwargs["endpoint"] == "/internal/stock/import"
    assert call_service.await_args_list[1].kwargs["json_body"]["operation_id"] == "IMPORT-TEST-001"
