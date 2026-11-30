"""
schemas.py – Pydantic schemas cho Payment Service.

Trách nhiệm:
    - Định nghĩa dữ liệu yêu cầu và phản hồi giao dịch thanh toán giả lập.
    - Validation chặt chẽ: amount > 0, <= SQLITE_MAX_INT, không chấp nhận số thực,
      transaction_code và invoice_id không rỗng.
"""

from typing import Optional
from pydantic import BaseModel, Field, field_validator
from backend.common.constants import PaymentMethod, PaymentStatus

SQLITE_MAX_INT = 9_223_372_036_854_775_807


class HealthResponse(BaseModel):
    """Schema phản hồi kiểm tra trạng thái dịch vụ."""
    service: str
    status: str
    version: str


class PaymentConfirmRequest(BaseModel):
    """Dữ liệu yêu cầu ghi nhận xác nhận thanh toán giả lập."""
    invoice_id: str = Field(min_length=1, max_length=50, description="Mã hóa đơn cần thanh toán")
    transaction_code: str = Field(min_length=1, max_length=100, description="Mã giao dịch ngân hàng / biên lai duy nhất")
    amount: int = Field(gt=0, le=SQLITE_MAX_INT, description="Số tiền thanh toán (phải lớn hơn 0 VNĐ)")
    payment_method: PaymentMethod = Field(description="Phương thức: CASH hoặc BANK_TRANSFER")
    order_id: Optional[str] = Field(default=None, max_length=50, description="Mã đơn hàng liên quan (nếu có)")
    expected_amount: Optional[int] = Field(
        default=None,
        ge=0,
        le=SQLITE_MAX_INT,
        description="Số tiền phải thanh toán của hóa đơn (Integration Service truyền sang để đối chiếu)",
    )
    invoice_status: Optional[str] = Field(
        default=None,
        max_length=20,
        description="Trạng thái hóa đơn từ Invoice Service (ACTIVE | CANCELLED)",
    )

    @field_validator("invoice_id", "transaction_code")
    @classmethod
    def validate_not_blank(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Giá trị không được rỗng hoặc chỉ chứa khoảng trắng")
        return stripped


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


class PaymentSummaryResponse(BaseModel):
    """Thống kê giao dịch và doanh thu thực thu mô phỏng (chỉ tính SUCCESS)."""
    total_transactions: int
    success_transactions: int
    failed_transactions: int
    pending_transactions: int
    total_success_amount: int
    cash_amount: int
    bank_transfer_amount: int
