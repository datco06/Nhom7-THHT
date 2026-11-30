"""
schemas.py – Định nghĩa Pydantic schemas cho Inventory Service.

Trách nhiệm:
    - Định nghĩa cấu trúc dữ liệu request và response bằng Pydantic.
    - Đảm bảo validation dữ liệu đầu vào tự động qua FastAPI.

Lưu ý:
    - Chưa triển khai schema chi tiết trong giai đoạn này.
    - Sẽ được bổ sung đầy đủ khi triển khai nghiệp vụ Inventory ở nhiệm vụ tiếp theo.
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

# class ProductCreate(BaseModel):
#     """Dữ liệu tạo sản phẩm mới."""
#     sku: str
#     name: str
#     description: str | None = None
#     category: str | None = None
#     unit_price: float
#     stock_qty: int = 0

# class ProductResponse(BaseModel):
#     """Dữ liệu phản hồi thông tin sản phẩm."""
#     product_id: int
#     sku: str
#     name: str
#     unit_price: float
#     stock_qty: int
#     created_at: str

# class StockCheckRequest(BaseModel):
#     """Yêu cầu kiểm tra tồn kho."""
#     product_id: int
#     quantity: int

# class StockCheckResponse(BaseModel):
#     """Kết quả kiểm tra tồn kho."""
#     product_id: int
#     available: int
#     sufficient: bool

# class StockExportRequest(BaseModel):
#     """Yêu cầu xuất kho."""
#     product_id: int
#     quantity: int
#     order_id: int
