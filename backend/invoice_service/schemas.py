"""
schemas.py – Pydantic schemas cho Invoice Service.

Trách nhiệm:
    - Định nghĩa dữ liệu đầu vào và đầu ra cho hóa đơn (Invoice).
    - Validation chặt chẽ: total_amount >= 0, order_id không rỗng.
"""

from typing import Optional
from pydantic import BaseModel, Field
from backend.common.constants import InvoicePaymentStatus, InvoiceStatus


class HealthResponse(BaseModel):
    """Schema phản hồi kiểm tra trạng thái dịch vụ."""
    service: str
    status: str
    version: str


class InvoiceCreate(BaseModel):
    """Dữ liệu yêu cầu lập hóa đơn từ đơn hàng đã xác nhận (Internal API)."""
    order_id: str = Field(min_length=1, description="Mã đơn hàng duy nhất")
    customer_id: str = Field(min_length=1, description="Mã khách hàng")
    total_amount: int = Field(ge=0, description="Tổng tiền hóa đơn phải thanh toán (VNĐ)")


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


class InvoiceCancelRequest(BaseModel):
    """Yêu cầu hủy hóa đơn."""
    reason: Optional[str] = Field(default=None, max_length=255)
