"""
schemas.py – Pydantic schemas cho Payment Service.

Trách nhiệm:
    - Định nghĩa dữ liệu yêu cầu và phản hồi giao dịch thanh toán giả lập.
    - Validation: amount > 0, transaction_code và invoice_id không rỗng.
"""

from typing import Optional
from pydantic import BaseModel, Field
from backend.common.constants import PaymentMethod, PaymentStatus


class HealthResponse(BaseModel):
    """Schema phản hồi kiểm tra trạng thái dịch vụ."""
    service: str
    status: str
    version: str


class PaymentConfirmRequest(BaseModel):
    """Dữ liệu yêu cầu ghi nhận xác nhận thanh toán giả lập."""
    invoice_id: str = Field(min_length=1, description="Mã hóa đơn cần thanh toán")
    transaction_code: str = Field(min_length=1, max_length=100, description="Mã giao dịch ngân hàng / biên lai duy nhất")
    amount: int = Field(gt=0, description="Số tiền thanh toán (phải lớn hơn 0 VNĐ)")
    payment_method: PaymentMethod = Field(description="Phương thức: CASH hoặc BANK_TRANSFER")
    order_id: Optional[str] = Field(default=None, description="Mã đơn hàng liên quan (nếu có)")


class PaymentResponse(BaseModel):
    """Dữ liệu phản hồi giao dịch thanh toán."""
    payment_id: str
    transaction_code: str
    invoice_id: str
    order_id: Optional[str] = None
    amount: int
    payment_method: PaymentMethod
    status: PaymentStatus
    failure_reason: Optional[str] = None
    confirmed_at: Optional[str] = None
    created_at: str
    updated_at: str
