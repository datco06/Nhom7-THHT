"""
schemas.py – Pydantic schemas cho Inventory Service.

Trách nhiệm:
    - Định nghĩa dữ liệu đầu vào và đầu ra cho sản phẩm (Product) và kho (Stock).
    - Validation chặt chẽ: giá >= 0, tồn kho >= 0, số lượng xuất/nhập > 0, không vượt SQLITE_MAX_INT.
    - Ngăn chặn việc sửa trực tiếp stock_quantity qua ProductUpdate (extra="forbid").
"""

from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator
from backend.common.constants import StockMovementType

SQLITE_MAX_INT = 9_223_372_036_854_775_807


class HealthResponse(BaseModel):
    """Schema phản hồi kiểm tra trạng thái dịch vụ."""
    service: str
    status: str
    version: str


# ---------------------------------------------------------------------------
# PRODUCT SCHEMAS
# ---------------------------------------------------------------------------

class ProductCreate(BaseModel):
    """Dữ liệu tạo sản phẩm mới vào kho."""
    sku: str = Field(min_length=1, max_length=50, description="Mã SKU duy nhất")
    name: str = Field(min_length=1, max_length=150, description="Tên thiết bị điện tử")
    category: Optional[str] = Field(default=None, max_length=50)
    description: Optional[str] = Field(default=None, max_length=500)
    price: int = Field(ge=0, le=SQLITE_MAX_INT, description="Giá niêm yết tính bằng VNĐ")
    stock_quantity: int = Field(default=0, ge=0, le=SQLITE_MAX_INT, description="Số lượng nhập kho ban đầu")
    unit: Optional[str] = Field(default="cái", max_length=20)
    image_url: Optional[str] = Field(default=None, max_length=255)

    @field_validator("sku", "name")
    @classmethod
    def validate_not_blank(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Giá trị không được rỗng hoặc chỉ chứa khoảng trắng")
        return stripped

    @field_validator("category", "description", "unit", "image_url")
    @classmethod
    def strip_optional(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        stripped = v.strip()
        return stripped if stripped else None


class ProductUpdate(BaseModel):
    """Dữ liệu cập nhật thông tin sản phẩm (KHÔNG được sửa stock_quantity tại đây)."""
    model_config = ConfigDict(extra="forbid")

    sku: Optional[str] = Field(default=None, min_length=1, max_length=50)
    name: Optional[str] = Field(default=None, min_length=1, max_length=150)
    category: Optional[str] = Field(default=None, max_length=50)
    description: Optional[str] = Field(default=None, max_length=500)
    price: Optional[int] = Field(default=None, ge=0, le=SQLITE_MAX_INT)
    unit: Optional[str] = Field(default=None, max_length=20)
    image_url: Optional[str] = Field(default=None, max_length=255)
    is_active: Optional[int] = Field(default=None, ge=0, le=1)

    @field_validator("sku", "name")
    @classmethod
    def validate_not_blank(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        stripped = v.strip()
        if not stripped:
            raise ValueError("Giá trị không được rỗng hoặc chỉ chứa khoảng trắng")
        return stripped


class ProductResponse(BaseModel):
    """Dữ liệu phản hồi thông tin sản phẩm."""
    product_id: str
    sku: str
    name: str
    price: int
    stock_quantity: int
    stock_status: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    unit: Optional[str] = "cái"
    image_url: Optional[str] = None
    is_active: int = 1
    created_at: str
    updated_at: str


# ---------------------------------------------------------------------------
# STOCK MOVEMENT & CHECK SCHEMAS
# ---------------------------------------------------------------------------

class StockCheckItem(BaseModel):
    """Mặt hàng cần kiểm tra tồn kho."""
    product_id: str = Field(min_length=1)
    quantity: int = Field(ge=1, le=SQLITE_MAX_INT)

    @field_validator("product_id")
    @classmethod
    def validate_pid(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("product_id không được rỗng")
        return stripped


class StockCheckRequest(BaseModel):
    """Yêu cầu kiểm tra tồn kho nhiều sản phẩm đồng thời."""
    items: list[StockCheckItem] = Field(min_length=1)


class StockCheckItemResult(BaseModel):
    """Kết quả kiểm tra khả năng đáp ứng cho 1 mặt hàng."""
    product_id: str
    product_name: Optional[str] = None
    unit_price: Optional[int] = None
    requested_quantity: int
    available_quantity: int
    is_active: Optional[int] = None
    is_sufficient: bool
    is_available: bool = False


class StockCheckResponse(BaseModel):
    """Kết quả kiểm tra tồn kho tổng thể."""
    is_all_sufficient: bool = Field(description="True nếu toàn bộ sản phẩm trong đơn đều đủ hàng")
    results: list[StockCheckItemResult] = Field(default_factory=list)


class StockImportRequest(BaseModel):
    """Yêu cầu nhập thêm hàng vào kho."""
    product_id: str = Field(min_length=1)
    quantity: int = Field(ge=1, le=SQLITE_MAX_INT, description="Số lượng nhập kho (phải lớn hơn 0)")
    operation_id: str = Field(min_length=1, max_length=100, description="Mã chống xử lý lặp lại (Idempotency Key)")
    reason: Optional[str] = Field(default=None, max_length=255)

    @field_validator("product_id", "operation_id")
    @classmethod
    def validate_not_blank(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Giá trị không được rỗng")
        return stripped


class StockExportItem(BaseModel):
    """Mặt hàng cần xuất kho hoặc hoàn kho."""
    product_id: str = Field(min_length=1)
    quantity: int = Field(ge=1, le=SQLITE_MAX_INT)

    @field_validator("product_id")
    @classmethod
    def validate_pid(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("product_id không được rỗng")
        return stripped


class StockExportRequest(BaseModel):
    """Yêu cầu xuất kho cho đơn hàng (Internal API)."""
    operation_id: str = Field(min_length=1, max_length=100, description="Mã chống xử lý lặp lại (Idempotency Key)")
    order_id: Optional[str] = Field(default=None, max_length=50)
    items: list[StockExportItem] = Field(min_length=1)
    reason: Optional[str] = Field(default=None, max_length=255)

    @field_validator("operation_id")
    @classmethod
    def validate_op_id(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("operation_id không được rỗng")
        return stripped


class StockRestoreRequest(BaseModel):
    """Yêu cầu hoàn trả tồn kho khi đơn hàng bị hủy hoặc bồi hoàn (Saga Compensation)."""
    operation_id: str = Field(min_length=1, max_length=100, description="Mã chống xử lý lặp lại (Idempotency Key)")
    order_id: str = Field(min_length=1, max_length=50, description="Mã đơn hàng liên quan đến giao dịch xuất kho gốc")
    export_operation_id: Optional[str] = Field(default=None, max_length=100)
    items: list[StockExportItem] = Field(min_length=1)
    reason: Optional[str] = Field(default=None, max_length=255)

    @field_validator("operation_id", "order_id")
    @classmethod
    def validate_not_blank(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Giá trị không được rỗng")
        return stripped


class StockMovementResponse(BaseModel):
    """Bản ghi biến động kho."""
    movement_id: str
    operation_id: str
    product_id: str
    movement_type: StockMovementType
    quantity: int
    stock_before: int
    stock_after: int
    order_id: Optional[str] = None
    reason: Optional[str] = None
    created_at: str


class StockOperationResponse(BaseModel):
    """Kết quả thao tác kho (Import / Export / Restore) kèm các bản ghi biến động."""
    operation_id: str
    movement_type: StockMovementType
    order_id: Optional[str] = None
    movements: list[StockMovementResponse] = Field(default_factory=list)


class InventorySummaryResponse(BaseModel):
    """Thống kê tổng quan Inventory Service phục vụ Dashboard."""
    total_products: int
    active_products: int
    total_stock_quantity: int
    out_of_stock_products: int
    low_stock_products: int
    low_stock_threshold: int
    low_stock_items: list[ProductResponse] = Field(default_factory=list)
