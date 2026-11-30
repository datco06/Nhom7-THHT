"""
test_inventory_api.py – Kiểm thử HTTP API End-to-End của Inventory Service qua FastAPI TestClient.

Sử dụng database tạm thời để bảo đảm không thay đổi stock.db phát triển.
"""

from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from backend.inventory_service.config import settings
from backend.inventory_service.database import init_db
from backend.inventory_service.main import app


@pytest.fixture
def client(tmp_path: Path, monkeypatch):
    """Cấu hình TestClient trỏ vào stock.db tạm thời."""
    monkeypatch.setattr(settings, "database_dir", str(tmp_path))
    db_file = tmp_path / "stock.db"
    init_db(db_file)

    with TestClient(app) as test_client:
        yield test_client


def test_inventory_health_ready_and_openapi(client: TestClient):
    assert client.get("/").status_code == 200
    assert client.get("/health").json()["status"] == "running"

    r_ready = client.get("/ready")
    assert r_ready.status_code == 200
    assert r_ready.json()["database"] == "connected"

    paths = client.get("/openapi.json").json()["paths"]
    assert "/internal/products" in paths
    assert "/internal/stock/check" in paths
    assert "/internal/stock/import" in paths
    assert "/internal/stock/export" in paths
    assert "/internal/stock/restore" in paths
    assert "/internal/stock/movements" in paths
    assert "/internal/stock/operations/{operation_id}" in paths
    assert "/internal/stock/summary" in paths


def test_inventory_api_full_lifecycle(client: TestClient):
    # 1. Tạo sản phẩm với tồn đầu kỳ 50
    r_create = client.post(
        "/internal/products",
        json={
            "sku": "LOGI-TEST-01",
            "name": "Chuột không dây Logitech",
            "category": "Phụ kiện",
            "price": 250000,
            "stock_quantity": 50,
            "unit": "cái",
        },
        headers={"X-Correlation-ID": "CORR-INV-01"},
    )
    assert r_create.status_code == 201
    prod_data = r_create.json()
    assert prod_data["success"] is True
    assert prod_data["correlation_id"] == "CORR-INV-01"
    pid = prod_data["data"]["product_id"]

    # 2. Cố tình gửi stock_quantity vào PATCH /products/{id} -> 422 VALIDATION_ERROR
    r_bad_patch = client.patch(
        f"/internal/products/{pid}",
        json={"stock_quantity": 999},
    )
    assert r_bad_patch.status_code == 422
    assert r_bad_patch.json()["error"]["code"] == "VALIDATION_ERROR"

    # 3. Kiểm tra tồn kho (50 >= 3 -> sufficient)
    r_chk = client.post(
        "/internal/stock/check",
        json={"items": [{"product_id": pid, "quantity": 3}]},
    )
    assert r_chk.status_code == 200
    assert r_chk.json()["data"]["is_all_sufficient"] is True

    # 4. Xuất kho 3 (50 -> 47)
    export_payload = {
        "operation_id": "EXP-API-001",
        "order_id": "ORD-API-001",
        "items": [{"product_id": pid, "quantity": 3}],
    }
    r_exp1 = client.post("/internal/stock/export", json=export_payload)
    assert r_exp1.status_code == 200
    assert r_exp1.json()["data"]["movements"][0]["stock_after"] == 47

    # 5. Thử lại cùng operation_id -> tồn vẫn là 47
    r_exp2 = client.post("/internal/stock/export", json=export_payload)
    assert r_exp2.status_code == 200
    assert client.get(f"/internal/products/{pid}").json()["data"]["stock_quantity"] == 47

    # 6. Hoàn kho 3 (47 -> 50)
    r_rest = client.post(
        "/internal/stock/restore",
        json={
            "operation_id": "REST-API-001",
            "order_id": "ORD-API-001",
            "items": [{"product_id": pid, "quantity": 3}],
        },
    )
    assert r_rest.status_code == 200
    assert client.get(f"/internal/products/{pid}").json()["data"]["stock_quantity"] == 50

    # 7. Thử hoàn kho lần 2 -> 400 INVALID_RESTORE_REQUEST
    r_rest2 = client.post(
        "/internal/stock/restore",
        json={
            "operation_id": "REST-API-002",
            "order_id": "ORD-API-001",
            "items": [{"product_id": pid, "quantity": 3}],
        },
    )
    assert r_rest2.status_code == 400
    assert r_rest2.json()["error"]["code"] == "INVALID_RESTORE_REQUEST"

    # 8. Yêu cầu xuất 60 (> 50) -> 400 INSUFFICIENT_STOCK, tồn vẫn là 50
    r_over = client.post(
        "/internal/stock/export",
        json={
            "operation_id": "EXP-API-OVER",
            "order_id": "ORD-API-OVER",
            "items": [{"product_id": pid, "quantity": 60}],
        },
    )
    assert r_over.status_code == 400
    assert r_over.json()["error"]["code"] == "INSUFFICIENT_STOCK"
    assert client.get(f"/internal/products/{pid}").json()["data"]["stock_quantity"] == 50

    # 9. Tra cứu lịch sử biến động & thống kê kho
    r_mv = client.get(f"/internal/stock/movements?product_id={pid}")
    assert r_mv.status_code == 200
    assert r_mv.json()["data"]["pagination"]["total_items"] == 3  # INIT + EXPORT + RESTORE

    r_sum = client.get("/internal/stock/summary")
    assert r_sum.status_code == 200
    assert r_sum.json()["data"]["total_products"] == 1
    assert r_sum.json()["data"]["total_stock_quantity"] == 50
