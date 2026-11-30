"""
test_invoice_api.py – Kiểm thử HTTP API End-to-End của Invoice Service qua FastAPI TestClient.
"""

from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from backend.invoice_service.config import settings
from backend.invoice_service.database import init_db
from backend.invoice_service.main import app


@pytest.fixture
def client(tmp_path: Path, monkeypatch):
    """Cấu hình TestClient trỏ vào invoice.db tạm thời."""
    monkeypatch.setattr(settings, "database_dir", str(tmp_path))
    db_file = tmp_path / "invoice.db"
    init_db(db_file)

    with TestClient(app) as test_client:
        yield test_client


def test_invoice_health_ready_and_openapi(client: TestClient):
    assert client.get("/").status_code == 200
    assert client.get("/health").json()["status"] == "running"

    r_ready = client.get("/ready")
    assert r_ready.status_code == 200
    assert r_ready.json()["database"] == "connected"

    paths = client.get("/openapi.json").json()["paths"]
    assert "/internal/invoices" in paths
    assert "/internal/invoices/order/{order_id}" in paths
    assert "/internal/invoices/{invoice_id}/payment-status" in paths
    assert "/internal/invoices/{invoice_id}/cancel" in paths
    assert "/internal/invoices/summary" in paths


def test_invoice_api_full_lifecycle(client: TestClient):
    # 1. Tạo hóa đơn lần 1 -> 201 Created
    payload = {"order_id": "ORD001", "customer_id": "KH001", "total_amount": 750000}
    r1 = client.post(
        "/internal/invoices",
        json=payload,
        headers={"X-Correlation-ID": "CORR-INV-API"},
    )
    assert r1.status_code == 201
    b1 = r1.json()
    assert b1["success"] is True
    assert b1["correlation_id"] == "CORR-INV-API"
    iid = b1["data"]["invoice_id"]
    assert b1["data"]["payment_status"] == "UNPAID"

    # 2. Gửi lại cùng request -> 200 OK (Idempotent replay)
    r2 = client.post("/internal/invoices", json=payload)
    assert r2.status_code == 200
    assert r2.json()["data"]["invoice_id"] == iid

    # 3. Gửi lại khác số tiền -> 409 IDEMPOTENCY_CONFLICT
    r3 = client.post("/internal/invoices", json={"order_id": "ORD001", "customer_id": "KH001", "total_amount": 900000})
    assert r3.status_code == 409
    assert r3.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"

    # 4. Tra cứu theo order_id
    r_ord = client.get("/internal/invoices/order/ORD001")
    assert r_ord.status_code == 200
    assert r_ord.json()["data"]["invoice_id"] == iid

    # 5. Cập nhật trạng thái thanh toán -> PAID
    r_pay = client.patch(
        f"/internal/invoices/{iid}/payment-status",
        json={"payment_status": "PAID", "amount": 750000},
    )
    assert r_pay.status_code == 200
    assert r_pay.json()["data"]["payment_status"] == "PAID"
    assert r_pay.json()["data"]["paid_at"] is not None

    # 6. Thử hủy hóa đơn đã PAID -> 409 INVOICE_ALREADY_PAID
    r_cancel = client.post(f"/internal/invoices/{iid}/cancel")
    assert r_cancel.status_code == 409
    assert r_cancel.json()["error"]["code"] == "INVOICE_ALREADY_PAID"
