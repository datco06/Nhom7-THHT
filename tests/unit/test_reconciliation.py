"""
Unit tests cho Data Reconciliation (reconciliation.py):
- CONSISTENT
- INCONSISTENT (thiếu hóa đơn, lệch tổng tiền, thiếu xuất kho)
- UNKNOWN khi dịch vụ phụ thuộc không khả dụng
"""

from unittest.mock import patch

import pytest

from backend.common.exceptions import BadGatewayException
from backend.integration_service.database import init_db
from backend.integration_service.reconciliation import (
    RECON_CONSISTENT,
    RECON_INCONSISTENT,
    RECON_UNKNOWN,
    reconcile_order,
)


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    from backend.integration_service.config import settings

    monkeypatch.setattr(settings, "database_dir", str(tmp_path))
    init_db()
    yield tmp_path / "integration.db"


@pytest.mark.asyncio
async def test_reconcile_order_consistent():
    async def fake_call(target_service, method, endpoint, operation, correlation_id, **kwargs):
        if target_service == "sales_service":
            return {"data": {"order_id": "ORD-1", "customer_id": "C1", "total_amount": 1000, "status": "COMPLETED"}}
        if target_service == "invoice_service":
            return {"data": {"items": [{"invoice_id": "INV-1", "customer_id": "C1", "total_amount": 1000, "payment_status": "PAID"}]}}
        if target_service == "inventory_service":
            return {"data": {"items": [{"movement_type": "EXPORT", "quantity": 1}]}}
        if target_service == "payment_service":
            return {"data": {"items": [{"payment_status": "SUCCESS", "amount": 1000}]}}
        raise AssertionError(target_service)

    with patch("backend.integration_service.reconciliation.call_service", side_effect=fake_call):
        res = await reconcile_order("ORD-1")
    assert res["status"] == RECON_CONSISTENT
    assert res["issues"] == []


@pytest.mark.asyncio
async def test_reconcile_order_inconsistent_amount_and_missing_export():
    async def fake_call(target_service, method, endpoint, operation, correlation_id, **kwargs):
        if target_service == "sales_service":
            return {"data": {"order_id": "ORD-2", "customer_id": "C1", "total_amount": 2000, "status": "CONFIRMED"}}
        if target_service == "invoice_service":
            return {"data": {"items": [{"invoice_id": "INV-2", "customer_id": "C1", "total_amount": 1000, "payment_status": "UNPAID"}]}}
        if target_service == "inventory_service":
            return {"data": {"items": []}}
        if target_service == "payment_service":
            return {"data": {"items": []}}
        raise AssertionError(target_service)

    with patch("backend.integration_service.reconciliation.call_service", side_effect=fake_call):
        res = await reconcile_order("ORD-2")
    assert res["status"] == RECON_INCONSISTENT
    assert len(res["issues"]) >= 2


@pytest.mark.asyncio
async def test_reconcile_order_unknown_when_service_down():
    async def fake_call(target_service, method, endpoint, operation, correlation_id, **kwargs):
        raise BadGatewayException("sales_service", "down")

    with patch("backend.integration_service.reconciliation.call_service", side_effect=fake_call):
        res = await reconcile_order("ORD-3")
    assert res["status"] == RECON_UNKNOWN
    assert "sales_service" in res["unavailable_services"]
