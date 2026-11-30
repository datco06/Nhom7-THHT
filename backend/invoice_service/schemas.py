"""
schemas.py – Pydantic schemas cho Invoice Service.

Trách nhiệm:
    - Định nghĩa dữ liệu đầu vào và đầu ra cho hóa đơn (Invoice).
    - Validation chặt chẽ: total_amount >= 0, <= SQLITE_MAX_INT, order_id và customer_id không rỗng.
"""

from typing import Optional
from pydantic import BaseModel, Field, field_validator
from backend.common.constants import InvoicePaymentStatus, InvoiceStatus

SQLITE_MAX_INT = 9_223_372_036_854_775_807


class HealthResponse(BaseModel):
    """Schema phản hồi kiểm tra trạng thái dịch vụ."""
    service: str
    status: str
    version: str


class InvoiceCreate(BaseModel):
    """Dữ liệu yêu cầu lập hóa đơn từ đơn hàng đã xác nhận (Internal API)."""
    order_id: str = Field(min_length=1, max_length=50, description="Mã đơn hàng duy nhất")
    customer_id: str = Field(min_length=1, max_length=50, description="Mã khách hàng")
    total_amount: int = Field(ge=0, le=SQLITE_MAX_INT, description="Tổng tiền hóa đơn phải thanh toán (VNĐ)")

    @field_validator("order_id", "customer_id")
    @classmethod
    def validate_not_blank(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Giá trị không được rỗng hoặc chỉ chứa khoảng trắng")
        return stripped


class InvoiceResponse(BaseModel):
    """Dữ liệu phản hồi thông tin hóa đơn."""
    invoice_id: str
    order_id: str
    customer_id: str
    total_amount: int
    payment_status: InvoicePaymentStatus
    invoice_status: InvoiceStatus
    issued_at: str
    paid_at: Optional[str] = None
    created_at: str
    updated_at: str


class InvoicePaymentStatusUpdate(BaseModel):
    """Yêu cầu cập nhật trạng thái thanh toán của hóa đơn (Internal API)."""
    payment_status: InvoicePaymentStatus
    paid_at: Optional[str] = Field(default=None, description="Thời điểm xác nhận tiền về (ISO 8601 UTC)")
    amount: Optional[int] = Field(default=None, ge=0, le=SQLITE_MAX_INT, description="Số tiền xác nhận để đối chiếu (tùy chọn)")


class InvoiceCancelRequest(BaseModel):
    """Yêu cầu hủy hóa đơn."""
    reason: Optional[str] = Field(default=None, max_length=255)


class InvoiceSummaryResponse(BaseModel):
    """Thống kê tổng quan hóa đơn phục vụ Dashboard."""
    total_invoices: int
    active_invoices: int
    cancelled_invoices: int
    unpaid_invoices: int
    paid_invoices: int
    total_amount: int
    unpaid_amount: int
    paid_amount: int = Field(
        description="Tổng giá trị hóa đơn đã đánh dấu PAID (doanh thu thực thu chính thức đối chiếu từ Payment Service)"
    )
