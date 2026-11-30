"""
End-to-End tests cho toàn bộ hệ thống MiniERP (5 dịch vụ: Integration, Sales, Inventory, Invoice, Payment).
Sử dụng httpx.ASGITransport để kết nối trực tiếp 5 FastAPI app với 5 SQLite DB tạm.
"""

import httpx
import pytest

from backend.integration_service.api_client import client_manager
from backend.integration_service.config import settings as integration_settings
from backend.integration_service.database import init_db as init_integration_db
from backend.integration_service.main import app as integration_app
from backend.inventory_service.config import settings as inventory_settings
from backend.inventory_service.database import init_db as init_inventory_db
from backend.inventory_service.main import app as inventory_app
from backend.invoice_service.config import settings as invoice_settings
from backend.invoice_service.database import init_db as init_invoice_db
from backend.invoice_service.main import app as invoice_app
from backend.payment_service.config import settings as payment_settings
from backend.payment_service.database import init_db as init_payment_db
from backend.payment_service.main import app as payment_app
from backend.sales_service.config import settings as sales_settings
from backend.sales_service.database import init_db as init_sales_db
from backend.sales_service.main import app as sales_app


@pytest.fixture(autouse=True)
def temp_all_dbs(tmp_path, monkeypatch):
    for cfg in (
        integration_settings,
        sales_settings,
        inventory_settings,
        invoice_settings,
        payment_settings,
    ):
        monkeypatch.setattr(cfg, "database_dir", str(tmp_path))

    init_integration_db()
    init_sales_db()
    init_inventory_db()
    init_invoice_db()
    init_payment_db()
    yield tmp_path


@pytest.mark.asyncio
async def test_full_erp_order_and_payment_e2e(monkeypatch):
    transports = {
        8001: httpx.ASGITransport(app=sales_app),
        8002: httpx.ASGITransport(app=inventory_app),
        8003: httpx.ASGITransport(app=invoice_app),
        8004: httpx.ASGITransport(app=payment_app),
    }

    class MultiServiceTransport(httpx.AsyncBaseTransport):
        async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
            port = request.url.port
            return await transports[port].handle_async_request(request)

    shared_client = httpx.AsyncClient(transport=MultiServiceTransport())
    monkeypatch.setattr(client_manager, "get_client", lambda: shared_client)

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=integration_app), base_url="http://integration"
    ) as gw:
        # 1. Tạo khách hàng & sản phẩm qua Integration Gateway
        cust_res = await gw.post(
            "/api/customers",
            json={
                "name": "Nguyen Van E2E",
                "email": "e2e@minierp.local",
                "phone": "0901234567",
                "address": "Ha Noi",
            },
        )
        assert cust_res.status_code == 201
        customer_id = cust_res.json()["data"]["customer_id"]

        prod_res = await gw.post(
            "/api/products",
            json={
                "sku": "E2E-LAP-01",
                "name": "Laptop E2E",
                "category": "Laptop",
                "price": 15000000,
                "stock_quantity": 10,
            },
        )
        assert prod_res.status_code == 201
        product_id = prod_res.json()["data"]["product_id"]

        # 2. Đặt hàng tích hợp (POST /api/orders) với Idempotency-Key
        order_payload = {
            "customer_id": customer_id,
            "items": [{"product_id": product_id, "quantity": 1}],
            "note": "E2E test order",
        }
        order_res = await gw.post(
            "/api/orders",
            json=order_payload,
            headers={"Idempotency-Key": "e2e-order-1"},
        )
        assert order_res.status_code == 201
        order_data = order_res.json()["data"]
        order_id = order_data["order_id"]
        invoice_id = order_data["invoice"]["invoice_id"]
        total_amount = order_data["total_amount"]
        assert order_data["status"] == "CONFIRMED"

        # 3. Xác nhận thanh toán tích hợp (POST /api/payments/confirm)
        pay_res = await gw.post(
            "/api/payments/confirm",
            json={
                "invoice_id": invoice_id,
                "transaction_code": "E2E-TXN-001",
                "amount": total_amount,
                "payment_method": "BANK_TRANSFER",
            },
            headers={"Idempotency-Key": "e2e-pay-1"},
        )
        assert pay_res.status_code == 200
        pay_data = pay_res.json()["data"]
        assert pay_data["payment_status"] == "PAID"
        assert pay_data["invoice_status"] == "ACTIVE"

        # 4. Kiểm tra đơn hàng đã chuyển sang COMPLETED
        get_order_res = await gw.get(f"/api/orders/{order_id}")
        assert get_order_res.status_code == 200
        assert get_order_res.json()["data"]["status"] == "COMPLETED"

        # 5. Kiểm tra integration logs đã được ghi nhận
        logs_res = await gw.get("/api/integration/logs")
        assert logs_res.status_code == 200
        assert len(logs_res.json()["data"]) >= 1

    await shared_client.aclose()
