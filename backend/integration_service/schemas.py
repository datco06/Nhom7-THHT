"""
schemas.py – Pydantic schemas cho Integration Service.

Trách nhiệm:
    - Định nghĩa dữ liệu Public API dành cho Frontend (Dashboard, Place Order, Confirm Payment).
    - Định nghĩa dữ liệu truy vết (Integration Logs) và trạng thái Saga Workflow.
"""

from typing import Optional, Any
from pydantic import BaseModel, Field
from backend.common.constants import PaymentMethod, WorkflowStatus, IntegrationLogStatus


class HealthResponse(BaseModel):
    """Schema phản hồi kiểm tra trạng thái dịch vụ."""
    service: str
    status: str
    version: str


# ---------------------------------------------------------------------------
# PUBLIC WORKFLOW API SCHEMAS (Dành cho Frontend)
# ---------------------------------------------------------------------------

class PlaceOrderItem(BaseModel):
    """Mặt hàng trong yêu cầu tạo đơn hàng tích hợp."""
    product_id: str = Field(min_length=1, description="Mã sản phẩm thiết bị điện tử")
    quantity: int = Field(ge=1, description="Số lượng mua (>= 1)")


class PlaceOrderRequest(BaseModel):
    """Yêu cầu tạo đơn hàng tích hợp gửi từ Frontend tới Integration Service."""
    customer_id: str = Field(min_length=1, description="Mã khách hàng")
    items: list[PlaceOrderItem] = Field(min_length=1, description="Danh sách sản phẩm (tối thiểu 1 sản phẩm)")
    note: Optional[str] = Field(default=None, max_length=500, description="Ghi chú đơn hàng")


class InvoiceSummary(BaseModel):
    """Thông tin tóm tắt hóa đơn đính kèm đơn hàng."""
    invoice_id: str
    payment_status: str
    total_amount: int


class PlaceOrderResponseData(BaseModel):
    """Dữ liệu đơn hàng sau khi hoàn tất quy trình tích hợp (Tạo đơn -> Xuất kho -> Lập hóa đơn)."""
    order_id: str
    customer_id: str
    status: str
    total_amount: int
    items: list[dict[str, Any]] = Field(default_factory=list)
    invoice: Optional[InvoiceSummary] = None


class ConfirmPaymentRequest(BaseModel):
    """Yêu cầu xác nhận thanh toán gửi từ Frontend tới Integration Service."""
    invoice_id: str = Field(min_length=1, description="Mã hóa đơn cần thanh toán")
    transaction_code: str = Field(min_length=1, max_length=100, description="Mã giao dịch ngân hàng / biên lai")
    amount: int = Field(gt=0, description="Số tiền thanh toán (VNĐ)")
    payment_method: PaymentMethod = Field(description="Phương thức thanh toán (CASH | BANK_TRANSFER)")


class ConfirmPaymentResponseData(BaseModel):
    """Dữ liệu trả về sau khi xác nhận thanh toán và đồng bộ hóa đơn thành công."""
    payment_id: str
    invoice_id: str
    transaction_code: str
    amount: int
    payment_status: str
    invoice_status: str
    confirmed_at: str


# ---------------------------------------------------------------------------
# DASHBOARD SCHEMAS
# ---------------------------------------------------------------------------

class DashboardSummaryResponse(BaseModel):
    """Tổng hợp chỉ số KPI thống kê toàn hệ thống."""
    total_orders: int = Field(default=0, description="Tổng số đơn hàng đã tạo")
    completed_orders: int = Field(default=0, description="Số đơn hàng đã hoàn tất thành công")
    unpaid_invoices: int = Field(default=0, description="Số hóa đơn chưa thanh toán")
    paid_invoices: int = Field(default=0, description="Số hóa đơn đã thanh toán")
    total_revenue: int = Field(default=0, description="Tổng doanh thu đã thực thu (VNĐ)")
    total_products: int = Field(default=0, description="Tổng số mặt hàng thiết bị điện tử đang kinh doanh")
    total_stock_quantity: int = Field(default=0, description="Tổng số lượng sản phẩm vật lý còn trong kho")
    low_stock_products: int = Field(default=0, description="Số sản phẩm có tồn kho thấp (<= 5 cái)")


class RecentOrderSummary(BaseModel):
    """Tóm tắt đơn hàng gần đây hiển thị trên Dashboard."""
    order_id: str
    customer_id: str
    customer_name: Optional[str] = None
    total_amount: int
    status: str
    created_at: str


class ServiceStatusItem(BaseModel):
    """Trạng thái chi tiết của một dịch vụ thành phần."""
    service: str
    port: int
    status: str
    database: str
    response_time_ms: Optional[int] = None


class ServiceStatusResponse(BaseModel):
    """Trạng thái tổng thể toàn bộ 5 dịch vụ."""
    services: list[ServiceStatusItem] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# INTEGRATION LOGS & SAGA WORKFLOW SCHEMAS
# ---------------------------------------------------------------------------

class IntegrationLogResponse(BaseModel):
    """Bản ghi nhật ký tích hợp phục vụ giám sát và kiểm thử."""
    log_id: str
    correlation_id: str
    source_service: str
    target_service: str
    operation: str
    http_method: str
    endpoint: str
    status: IntegrationLogStatus
    created_at: str
    order_id: Optional[str] = None
    invoice_id: Optional[str] = None
    request_payload: Optional[str] = None
    response_payload: Optional[str] = None
    http_status: Optional[int] = None
    duration_ms: Optional[int] = None
    error_message: Optional[str] = None


class WorkflowStateResponse(BaseModel):
    """Trạng thái điều phối tiến trình tích hợp (Saga Workflow)."""
    workflow_id: str
    correlation_id: str
    order_id: str
    workflow_type: str
    current_step: str
    status: WorkflowStatus
    retry_count: int
    created_at: str
    updated_at: str
    invoice_id: Optional[str] = None
    last_error: Optional[str] = None
