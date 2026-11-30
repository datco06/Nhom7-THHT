"""
schemas.py – Định nghĩa Pydantic schemas cho Integration Service.

Trách nhiệm:
    - Định nghĩa cấu trúc dữ liệu request và response cho Integration Service.
    - Bao gồm schema cho workflow request (tạo đơn hàng tích hợp) và
      schema cho Integration Log.

Lưu ý:
    - Chưa triển khai schema chi tiết trong giai đoạn này.
    - Sẽ được bổ sung đầy đủ khi triển khai workflow nghiệp vụ.
"""

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Schema phản hồi kiểm tra trạng thái dịch vụ."""

    service: str
    status: str
    version: str


class ServiceStatusResponse(BaseModel):
    """Trạng thái của tất cả các dịch vụ trong hệ thống."""

    integration_service: str
    sales_service: str
    inventory_service: str
    invoice_service: str
    payment_service: str


# =============================================================================
# Các schema dự kiến (chưa triển khai)
# =============================================================================

# class PlaceOrderRequest(BaseModel):
#     """Yêu cầu tạo đơn hàng tích hợp – gửi từ Frontend."""
#     customer_id: int
#     items: list[dict]  # [{product_id, quantity}]

# class PlaceOrderResponse(BaseModel):
#     """Kết quả tạo đơn hàng tích hợp."""
#     order_id: int
#     invoice_id: int
#     status: str
#     message: str

# class IntegrationLogResponse(BaseModel):
#     """Bản ghi nhật ký tích hợp."""
#     log_id: int
#     workflow: str
#     step: str
#     status: str
#     request_payload: str | None
#     response_payload: str | None
#     created_at: str
