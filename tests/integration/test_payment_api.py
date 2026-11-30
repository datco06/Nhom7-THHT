"""
test_payment_api.py – Kiểm thử HTTP API End-to-End của Payment Service qua FastAPI TestClient.
"""

from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from backend.payment_service.config import settings
from backend.payment_service.database import init_db
from backend.payment_service.main import app


@pytest.fixture
def client(tmp_path: Path, monkeypatch):
    """Cấu hình TestClient trỏ vào payment.db tạm thời."""
    monkeypatch.setattr(settings, "database_dir", str(tmp_path))
    db_file = tmp_path / "payment.db"
    init_db(db_file)

    with TestClient(app) as test_client:
        yield test_client


def test_payment_health_ready_and_openapi(client: TestClient):
    assert client.get("/").status_code == 200
    assert client.get("/health").json()["status"] == "running"

    r_ready = client.get("/ready")
    assert r_ready.status_code == 200
    assert r_ready.json()["database"] == "connected"

    paths = client.get("/openapi.json").json()["paths"]
    assert "/internal/payments/confirm" in paths
    assert "/internal/payments/{payment_id}" in paths
    assert "/internal/payments/transaction/{transaction_code}" in paths
    assert "/internal/payments/invoice/{invoice_id}/success" in paths
    assert "/internal/payments/summary" in paths


def test_payment_api_full_lifecycle(client: TestClient):
    payload = {
        "invoice_id": "INV001",
        "order_id": "ORD001",
        "transaction_code": "TXN001",
        "amount": 750000,
        "expected_amount": 750000,
        "payment_method": "BANK_TRANSFER",
    }

    # 1. Xác nhận thanh toán lần 1 -> 201 Created
    r1 = client.post(
        "/internal/payments/confirm",
        json=payload,
        headers={"X-Correlation-ID": "CORR-PAY-API"},
    )
    assert r1.status_code == 201
    b1 = r1.json()
    assert b1["success"] is True
    assert b1["correlation_id"] == "CORR-PAY-API"
    pid = b1["data"]["payment_id"]
    assert b1["data"]["status"] == "SUCCESS"

    # 2. Gửi lại TXN001 giống hệt -> 200 OK (Idempotent replay)
    r2 = client.post("/internal/payments/confirm", json=payload)
    assert r2.status_code == 200
    assert r2.json()["data"]["payment_id"] == pid

    # 3. Gửi lại TXN001 nhưng khác số tiền -> 409 IDEMPOTENCY_CONFLICT
    r3 = client.post(
        "/internal/payments/confirm",
        json={**payload, "amount": 800000, "expected_amount": 800000},
    )
    assert r3.status_code == 409
    assert r3.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"

    # 4. Dùng TXN002 cho cùng INV001 -> 409 INVOICE_ALREADY_PAID
    r4 = client.post(
        "/internal/payments/confirm",
        json={**payload, "transaction_code": "TXN002"},
    )
    assert r4.status_code == 409
    assert r4.json()["error"]["code"] == "INVOICE_ALREADY_PAID"

    # 5. Tra cứu theo transaction_code, invoice_id, payment_id & summary
    assert client.get("/internal/payments/transaction/TXN001").json()["data"]["payment_id"] == pid
    assert client.get("/internal/payments/invoice/INV001/success").json()["data"]["payment_id"] == pid
    assert client.get(f"/internal/payments/{pid}").json()["data"]["amount"] == 750000

    r_sum = client.get("/internal/payments/summary")
    assert r_sum.status_code == 200
    assert r_sum.json()["data"]["total_success_amount"] == 750000
