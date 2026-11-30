"""
test_sales_api.py – Kiểm thử HTTP API End-to-End của Sales Service qua FastAPI TestClient.

Sử dụng database tạm thời thông qua monkeypatch để không ảnh hưởng database phát triển.
"""

from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from backend.sales_service.database import init_db
from backend.sales_service.main import app
from backend.sales_service.config import settings


@pytest.fixture
def client(tmp_path: Path, monkeypatch):
    """Cấu hình TestClient trỏ vào thư mục database tạm thời."""
    monkeypatch.setattr(settings, "database_dir", str(tmp_path))
    db_file = tmp_path / "sales.db"
    init_db(db_file)

    with TestClient(app) as test_client:
        yield test_client


def test_health_and_ready_endpoints(client: TestClient):
    r_root = client.get("/")
    assert r_root.status_code == 200
    assert r_root.json()["service"] == "sales_service"

    r_health = client.get("/health")
    assert r_health.status_code == 200
    assert r_health.json()["status"] == "running"

    r_ready = client.get("/ready")
    assert r_ready.status_code == 200
    assert r_ready.json()["database"] == "connected"

    r_openapi = client.get("/openapi.json")
    assert r_openapi.status_code == 200
    paths = r_openapi.json()["paths"]
    assert "/internal/customers" in paths
    assert "/internal/orders" in paths
    assert "/internal/orders/{order_id}/status" in paths


def test_api_customers_crud_and_errors(client: TestClient):
    # Tạo khách hàng với X-Correlation-ID
    r_create = client.post(
        "/internal/customers",
        json={"name": "Nguyễn Văn Test", "phone": "0912345678", "email": "test@ptit.edu.vn"},
        headers={"X-Correlation-ID": "CORR-TEST-01"},
    )
    assert r_create.status_code == 201
    body = r_create.json()
    assert body["success"] is True
    assert body["correlation_id"] == "CORR-TEST-01"
    customer_id = body["data"]["customer_id"]

    # Validation error (tên rỗng) -> 422 ErrorResponse chuẩn
    r_invalid = client.post("/internal/customers", json={"name": "   "})
    assert r_invalid.status_code == 422
    err_body = r_invalid.json()
    assert err_body["success"] is False
    assert err_body["error"]["code"] == "VALIDATION_ERROR"

    # Lấy chi tiết
    r_get = client.get(f"/internal/customers/{customer_id}")
    assert r_get.status_code == 200
    assert r_get.json()["data"]["name"] == "Nguyễn Văn Test"

    # Không tìm thấy -> 404 CUSTOMER_NOT_FOUND
    r_404 = client.get("/internal/customers/KH-NOPE")
    assert r_404.status_code == 404
    assert r_404.json()["error"]["code"] == "CUSTOMER_NOT_FOUND"

    # Cập nhật khách hàng
    r_patch = client.patch(
        f"/internal/customers/{customer_id}",
        json={"address": "Hà Đông, Hà Nội"},
    )
    assert r_patch.status_code == 200
    assert r_patch.json()["data"]["address"] == "Hà Đông, Hà Nội"

    # Danh sách phân trang
    r_list = client.get("/internal/customers?page=1&page_size=10&search=Test")
    assert r_list.status_code == 200
    assert r_list.json()["data"]["pagination"]["total_items"] == 1


def test_api_orders_lifecycle_and_idempotency(client: TestClient):
    # Tạo khách hàng trước
    c_resp = client.post("/internal/customers", json={"name": "Trần Thị API"})
    customer_id = c_resp.json()["data"]["customer_id"]

    order_payload = {
        "order_id": "ORD-API-001",
        "customer_id": customer_id,
        "items": [
            {"product_id": "SP001", "product_name": "Chuột Logitech", "quantity": 2, "unit_price": 250000},
            {"product_id": "SP002", "product_name": "Bàn phím cơ", "quantity": 1, "unit_price": 850000},
        ],
        "note": "Test API",
    }

    # Tạo đơn hàng lần 1 -> 201 Created
    r_ord1 = client.post(
        "/internal/orders",
        json=order_payload,
        headers={"X-Correlation-ID": "CORR-ORD-1"},
    )
    assert r_ord1.status_code == 201
    ord_data = r_ord1.json()
    assert ord_data["success"] is True
    assert ord_data["correlation_id"] == "CORR-ORD-1"
    assert ord_data["data"]["total_amount"] == 1350000
    assert ord_data["data"]["status"] == "PENDING"
    assert ord_data["data"]["customer"]["name"] == "Trần Thị API"

    # Gửi lại giống hệt -> 200 OK (Idempotent)
    r_ord2 = client.post("/internal/orders", json=order_payload)
    assert r_ord2.status_code == 200
    assert r_ord2.json()["data"]["order_id"] == "ORD-API-001"

    # Gửi lại khác nội dung -> 409 IDEMPOTENCY_CONFLICT
    bad_payload = {**order_payload, "note": "Thay đổi ghi chú"}
    r_ord3 = client.post("/internal/orders", json=bad_payload)
    assert r_ord3.status_code == 409
    assert r_ord3.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"

    # Cập nhật trạng thái: PENDING -> PROCESSING -> CONFIRMED
    r_st1 = client.patch("/internal/orders/ORD-API-001/status", json={"status": "PROCESSING"})
    assert r_st1.status_code == 200
    assert r_st1.json()["data"]["status"] == "PROCESSING"

    r_st2 = client.patch("/internal/orders/ORD-API-001/status", json={"status": "CONFIRMED"})
    assert r_st2.status_code == 200
    assert r_st2.json()["data"]["status"] == "CONFIRMED"

    # Chuyển trạng thái sai: CONFIRMED -> REJECTED -> 409 INVALID_ORDER_STATUS
    r_bad_st = client.patch("/internal/orders/ORD-API-001/status", json={"status": "REJECTED"})
    assert r_bad_st.status_code == 409
    assert r_bad_st.json()["error"]["code"] == "INVALID_ORDER_STATUS"

    # Thống kê Sales Summary
    r_sum = client.get("/internal/orders/summary")
    assert r_sum.status_code == 200
    sum_data = r_sum.json()["data"]
    assert sum_data["total_orders"] == 1
    assert sum_data["total_order_value"] == 1350000
    assert sum_data["orders_by_status"]["CONFIRMED"] == 1
