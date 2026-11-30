"""
schemas.py – Định nghĩa Pydantic schemas cho Payment Service.

Trách nhiệm:
    - Định nghĩa cấu trúc dữ liệu request và response bằng Pydantic.
    - Đảm bảo validation dữ liệu đầu vào tự động qua FastAPI.

Lưu ý:
    - Chưa triển khai schema chi tiết trong giai đoạn này.
    - Sẽ được bổ sung đầy đủ khi triển khai nghiệp vụ Payment ở nhiệm vụ tiếp theo.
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

# class PaymentCreate(BaseModel):
#     """Dữ liệu tạo bản ghi thanh toán mới."""
#     invoice_id: int
#     amount: float
#     method: str  # cash | bank_transfer | card
#     reference: str | None = None

# class PaymentResponse(BaseModel):
#     """Dữ liệu phản hồi thông tin thanh toán."""
#     payment_id: int
#     invoice_id: int
#     amount: float
#     method: str
#     status: str
#     reference: str | None
#     paid_at: str
#     created_at: str
