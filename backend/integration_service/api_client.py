"""
api_client.py – HTTP client để Integration Service giao tiếp với các phân hệ.

Trách nhiệm:
    - Cung cấp các hàm async để gọi API của từng phân hệ.
    - Sử dụng httpx.AsyncClient cho tất cả HTTP request.
    - Áp dụng timeout từ cấu hình (settings.request_timeout).
    - Xử lý lỗi kết nối và trả về exception có ngữ nghĩa.

Cấu trúc dự kiến:
    - SalesClient   – Gọi API của Sales Service.
    - InventoryClient – Gọi API của Inventory Service.
    - InvoiceClient – Gọi API của Invoice Service.
    - PaymentClient – Gọi API của Payment Service.

Lưu ý:
    - Chưa triển khai trong giai đoạn này.
    - Chỉ Integration Service được phép sử dụng module này.
    - Các phân hệ nghiệp vụ (Sales, Inventory, Invoice, Payment) không
      được import api_client của Integration Service.
    - Timeout phải được áp dụng; không để request treo vô thời hạn.
"""

import httpx
from .config import settings


# =============================================================================
# HTTP clients sẽ được triển khai ở nhiệm vụ tiếp theo
# =============================================================================

# class SalesClient:
#     """HTTP client cho Sales Service."""
#
#     BASE_URL = settings.sales_service_url
#     TIMEOUT = settings.request_timeout
#
#     @classmethod
#     async def create_order(cls, payload: dict) -> dict:
#         async with httpx.AsyncClient(timeout=cls.TIMEOUT) as client:
#             resp = await client.post(f"{cls.BASE_URL}/api/v1/orders", json=payload)
#             resp.raise_for_status()
#             return resp.json()
#
#     @classmethod
#     async def update_order_status(cls, order_id: int, status: str) -> dict:
#         async with httpx.AsyncClient(timeout=cls.TIMEOUT) as client:
#             resp = await client.patch(
#                 f"{cls.BASE_URL}/api/v1/orders/{order_id}/status",
#                 json={"status": status},
#             )
#             resp.raise_for_status()
#             return resp.json()


# class InventoryClient:
#     """HTTP client cho Inventory Service."""
#
#     BASE_URL = settings.inventory_service_url
#     TIMEOUT = settings.request_timeout
#
#     @classmethod
#     async def check_stock(cls, product_id: int, quantity: int) -> dict:
#         async with httpx.AsyncClient(timeout=cls.TIMEOUT) as client:
#             resp = await client.post(
#                 f"{cls.BASE_URL}/api/v1/stock/check",
#                 json={"product_id": product_id, "quantity": quantity},
#             )
#             resp.raise_for_status()
#             return resp.json()
#
#     @classmethod
#     async def export_stock(cls, product_id: int, quantity: int, order_id: int) -> dict:
#         async with httpx.AsyncClient(timeout=cls.TIMEOUT) as client:
#             resp = await client.post(
#                 f"{cls.BASE_URL}/api/v1/stock/export",
#                 json={"product_id": product_id, "quantity": quantity, "order_id": order_id},
#             )
#             resp.raise_for_status()
#             return resp.json()


# class InvoiceClient:
#     """HTTP client cho Invoice Service."""
#
#     BASE_URL = settings.invoice_service_url
#     TIMEOUT = settings.request_timeout
#
#     @classmethod
#     async def create_invoice(cls, payload: dict) -> dict:
#         async with httpx.AsyncClient(timeout=cls.TIMEOUT) as client:
#             resp = await client.post(f"{cls.BASE_URL}/api/v1/invoices", json=payload)
#             resp.raise_for_status()
#             return resp.json()
#
#     @classmethod
#     async def update_status(cls, invoice_id: int, status: str, paid_at: str | None = None) -> dict:
#         async with httpx.AsyncClient(timeout=cls.TIMEOUT) as client:
#             resp = await client.patch(
#                 f"{cls.BASE_URL}/api/v1/invoices/{invoice_id}/status",
#                 json={"status": status, "paid_at": paid_at},
#             )
#             resp.raise_for_status()
#             return resp.json()


# class PaymentClient:
#     """HTTP client cho Payment Service."""
#
#     BASE_URL = settings.payment_service_url
#     TIMEOUT = settings.request_timeout
#
#     @classmethod
#     async def create_payment(cls, payload: dict) -> dict:
#         async with httpx.AsyncClient(timeout=cls.TIMEOUT) as client:
#             resp = await client.post(f"{cls.BASE_URL}/api/v1/payments", json=payload)
#             resp.raise_for_status()
#             return resp.json()
