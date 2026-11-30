"""
schemas.py – Định nghĩa Pydantic schemas cho Sales Service.

Trách nhiệm:
    - Định nghĩa cấu trúc dữ liệu request và response bằng Pydantic.
    - Đảm bảo validation dữ liệu đầu vào tự động qua FastAPI.
    - Phân tách rõ ràng giữa dữ liệu tạo mới (Create), cập nhật (Update)
      và phản hồi (Response).

Lưu ý:
    - Chưa triển khai schema chi tiết trong giai đoạn này.
    - Sẽ được bổ sung đầy đủ khi triển khai nghiệp vụ Sales ở nhiệm vụ tiếp theo.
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

# class CustomerCreate(BaseModel):
#     """Dữ liệu tạo khách hàng mới."""
#     name: str
#     email: str | None = None
#     phone: str | None = None
#     address: str | None = None

# class CustomerResponse(BaseModel):
#     """Dữ liệu phản hồi thông tin khách hàng."""
#     customer_id: int
#     name: str
#     email: str | None
#     phone: str | None
#     address: str | None
#     created_at: str

# class OrderCreate(BaseModel):
#     """Dữ liệu tạo đơn hàng mới."""
#     customer_id: int
#     items: list[OrderItemCreate]

# class OrderItemCreate(BaseModel):
#     """Chi tiết một sản phẩm trong đơn hàng."""
#     product_id: int
#     quantity: int

# class OrderResponse(BaseModel):
#     """Dữ liệu phản hồi thông tin đơn hàng."""
#     order_id: int
#     customer_id: int
#     status: str
#     total_amount: float
#     items: list[OrderItemResponse]
#     created_at: str
