"""
schemas.py – Định nghĩa Pydantic schemas cho Invoice Service.

Trách nhiệm:
    - Định nghĩa cấu trúc dữ liệu request và response bằng Pydantic.
    - Đảm bảo validation dữ liệu đầu vào tự động qua FastAPI.

Lưu ý:
    - Chưa triển khai schema chi tiết trong giai đoạn này.
    - Sẽ được bổ sung đầy đủ khi triển khai nghiệp vụ Invoice ở nhiệm vụ tiếp theo.
"""

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Schema phản hồi kiểm tra trạng thái dịch vụ."""

    service: str
    status: str
    version: str


# =============================================================================
# Các schema dự kiến (chưa triển khai)
# =============================================================================

# class InvoiceCreate(BaseModel):
#     """Dữ liệu tạo hóa đơn từ đơn hàng đã xác nhận."""
#     order_id: int
#     customer_id: int
#     customer_name: str
#     total_amount: float
#     due_date: str | None = None

# class InvoiceResponse(BaseModel):
#     """Dữ liệu phản hồi thông tin hóa đơn."""
#     invoice_id: int
#     order_id: int
#     customer_name: str
#     total_amount: float
#     status: str
#     issued_at: str
#     paid_at: str | None
#     due_date: str | None

# class InvoiceStatusUpdate(BaseModel):
#     """Yêu cầu cập nhật trạng thái hóa đơn."""
#     status: str
#     paid_at: str | None = None
