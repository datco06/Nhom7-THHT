"""
schemas.py – Pydantic schemas cho Sales Service.

Trách nhiệm:
    - Định nghĩa dữ liệu đầu vào và đầu ra cho khách hàng (Customer) và đơn hàng (Order).
    - Validation chặt chẽ: số lượng > 0, giá >= 0, giới hạn số nguyên SQLite, trường bắt buộc không rỗng.
"""

from typing import Optional
from pydantic import BaseModel, Field, field_validator
from backend.common.constants import OrderStatus

# Giới hạn số nguyên 64-bit có dấu trong SQLite
SQLITE_MAX_INT = 9_223_372_036_854_775_807


class HealthResponse(BaseModel):
    """Schema phản hồi kiểm tra trạng thái dịch vụ."""
    service: str
    status: str
    version: str


# ---------------------------------------------------------------------------
# CUSTOMER SCHEMAS
# ---------------------------------------------------------------------------

class CustomerCreate(BaseModel):
    """Dữ liệu yêu cầu tạo khách hàng mới."""
    name: str = Field(min_length=1, max_length=100, description="Họ và tên khách hàng")
    phone: Optional[str] = Field(default=None, max_length=20, description="Số điện thoại")
    email: Optional[str] = Field(default=None, max_length=100, description="Địa chỉ email")
    address: Optional[str] = Field(default=None, max_length=255, description="Địa chỉ nhận hàng")

    @field_validator("name")
    @classmethod
    def validate_name_not_blank(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Tên khách hàng không được rỗng hoặc chỉ chứa khoảng trắng")
        return stripped

    @field_validator("phone", "email", "address")
    @classmethod
    def strip_optional_text(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        stripped = v.strip()
        return stripped if stripped else None


class CustomerUpdate(BaseModel):
    """Dữ liệu yêu cầu cập nhật thông tin khách hàng."""
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    phone: Optional[str] = Field(default=None, max_length=20)
    email: Optional[str] = Field(default=None, max_length=100)
    address: Optional[str] = Field(default=None, max_length=255)
    is_active: Optional[int] = Field(default=None, ge=0, le=1)

    @field_validator("name")
    @classmethod
    def validate_name_not_blank(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        stripped = v.strip()
        if not stripped:
            raise ValueError("Tên khách hàng không được rỗng hoặc chỉ chứa khoảng trắng")
        return stripped

    @field_validator("phone", "email", "address")
    @classmethod
    def strip_optional_text(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        stripped = v.strip()
        return stripped if stripped else None


class CustomerResponse(BaseModel):
    """Dữ liệu phản hồi thông tin khách hàng."""
    customer_id: str
    name: str
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    is_active: int
    created_at: str
    updated_at: str


class CustomerSummary(BaseModel):
    """Thông tin tóm tắt khách hàng đính kèm chi tiết đơn hàng."""
    customer_id: str
    name: str
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None


# ---------------------------------------------------------------------------
# ORDER & ORDER ITEM SCHEMAS
# ---------------------------------------------------------------------------

class OrderItemCreate(BaseModel):
    """Chi tiết sản phẩm đặt mua từ phía client (tương thích NV03)."""
    product_id: str = Field(min_length=1, description="Mã sản phẩm thiết bị điện tử")
    quantity: int = Field(ge=1, le=SQLITE_MAX_INT, description="Số lượng đặt mua (phải lớn hơn 0)")


class InternalOrderItemCreate(BaseModel):
    """Chi tiết sản phẩm trong Internal Request từ Integration Service (kèm snapshot giá)."""
    product_id: str = Field(min_length=1, max_length=50, description="Mã sản phẩm")
    product_name: str = Field(min_length=1, max_length=200, description="Tên sản phẩm snapshot")
    quantity: int = Field(ge=1, le=SQLITE_MAX_INT, description="Số lượng đặt mua (> 0)")
    unit_price: int = Field(ge=0, le=SQLITE_MAX_INT, description="Đơn giá từ Inventory Service (VNĐ)")

    @field_validator("product_id", "product_name")
    @classmethod
    def validate_not_blank(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Giá trị không được để trống hoặc chỉ chứa khoảng trắng")
        return stripped


class OrderItemResponse(BaseModel):
    """Chi tiết dòng sản phẩm trong đơn hàng đã tạo."""
    item_id: int
    order_id: str
    product_id: str
    product_name: str
    quantity: int
    unit_price: int
    subtotal: int
    created_at: str


class OrderCreate(BaseModel):
    """Dữ liệu yêu cầu tạo đơn hàng cơ bản (tương thích NV03)."""
    customer_id: str = Field(min_length=1, description="Mã khách hàng")
    items: list[OrderItemCreate] = Field(min_length=1, description="Danh sách sản phẩm (ít nhất 1 sản phẩm)")
    note: Optional[str] = Field(default=None, max_length=500, description="Ghi chú đơn hàng")


class InternalOrderCreate(BaseModel):
    """Dữ liệu Internal Request tạo đơn hàng do Integration Service gửi sang Sales Service."""
    order_id: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=50,
        description="Mã đơn hàng do Integration Service cấp trước (phục vụ chống xử lý lặp)",
    )
    customer_id: str = Field(min_length=1, max_length=50, description="Mã khách hàng")
    items: list[InternalOrderItemCreate] = Field(
        min_length=1,
        description="Danh sách sản phẩm kèm đơn giá snapshot",
    )
    note: Optional[str] = Field(default=None, max_length=500, description="Ghi chú đơn hàng")

    @field_validator("customer_id")
    @classmethod
    def validate_customer_id(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("customer_id không được rỗng")
        return stripped


class OrderResponse(BaseModel):
    """Dữ liệu phản hồi thông tin đơn hàng."""
    order_id: str
    customer_id: str
    customer: Optional[CustomerSummary] = None
    total_amount: int
    status: OrderStatus
    note: Optional[str] = None
    items: list[OrderItemResponse] = Field(default_factory=list)
    created_at: str
    updated_at: str


class OrderStatusUpdate(BaseModel):
    """Yêu cầu cập nhật trạng thái đơn hàng (Internal API)."""
    status: OrderStatus
    note: Optional[str] = Field(default=None, max_length=500)


class SalesSummaryResponse(BaseModel):
    """Thống kê tổng quan của Sales Service phục vụ Dashboard."""
    total_orders: int
    orders_by_status: dict[str, int]
    total_order_value: int = Field(
        description="Tổng giá trị đơn hàng hợp lệ (CONFIRMED + COMPLETED), không phải doanh thu thực thu"
    )
    recent_orders: list[dict]
