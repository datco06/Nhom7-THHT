"""
routes.py – Internal REST API endpoints cho Payment Service.

Trách nhiệm:
    - Tiếp nhận xác nhận thanh toán giả lập (CASH, BANK_TRANSFER).
    - Cung cấp các endpoint tra cứu theo payment_id, transaction_code, invoice_id (SUCCESS),
      danh sách phân trang và thống kê doanh thu thực thu.
    - Trả về chuẩn Envelope ApiResponse / PaginatedData / ErrorResponse.
"""

from typing import Optional
from fastapi import APIRouter, Header, Query, Response

from backend.common.constants import PaymentMethod, PaymentStatus
from backend.common.responses import paginated_response, success_response
from backend.common.schemas import ApiResponse, ErrorResponse, PaginatedData

from . import services
from .schemas import (
    PaymentConfirmRequest,
    PaymentResponse,
    PaymentSummaryResponse,
)

router = APIRouter(prefix="/internal", tags=["Payment Internal API"])


@router.get(
    "/payments/summary",
    response_model=ApiResponse[PaymentSummaryResponse],
    summary="Thống kê doanh thu thanh toán",
    description="Tổng hợp số lượng giao dịch và doanh thu thực thu mô phỏng (chỉ tính các giao dịch SUCCESS).",
)
async def get_payment_summary(
    from_date: Optional[str] = Query(default=None),
    to_date: Optional[str] = Query(default=None),
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    summary = services.get_payment_summary(from_date=from_date, to_date=to_date)
    return success_response(
        data=summary,
        message="Lấy thống kê thanh toán thành công",
        correlation_id=x_correlation_id,
    )


@router.get(
    "/payments",
    response_model=ApiResponse[PaginatedData[PaymentResponse]],
    summary="Lấy danh sách giao dịch thanh toán",
    description="Tra cứu giao dịch có phân trang và lọc theo mã giao dịch, hóa đơn, đơn hàng, phương thức, trạng thái.",
)
async def list_payments(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    payment_id: Optional[str] = Query(default=None),
    transaction_code: Optional[str] = Query(default=None),
    invoice_id: Optional[str] = Query(default=None),
    order_id: Optional[str] = Query(default=None),
    payment_method: Optional[PaymentMethod] = Query(default=None),
    status: Optional[PaymentStatus] = Query(default=None),
    from_date: Optional[str] = Query(default=None),
    to_date: Optional[str] = Query(default=None),
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    items, total_items = services.list_payments(
        page=page,
        page_size=page_size,
        payment_id=payment_id,
        transaction_code=transaction_code,
        invoice_id=invoice_id,
        order_id=order_id,
        payment_method=payment_method.value if payment_method else None,
        status=status.value if status else None,
        from_date=from_date,
        to_date=to_date,
    )
    return paginated_response(
        items=items,
        page=page,
        page_size=page_size,
        total_items=total_items,
        message="Lấy danh sách giao dịch thanh toán thành công",
        correlation_id=x_correlation_id,
    )


@router.post(
    "/payments/confirm",
    status_code=201,
    response_model=ApiResponse[PaymentResponse],
    responses={
        400: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
    summary="Xác nhận thanh toán giả lập",
    description=(
        "Ghi nhận giao dịch thanh toán (CASH hoặc BANK_TRANSFER) với trạng thái SUCCESS. "
        "Chống thanh toán trùng qua UNIQUE(transaction_code) và Unique Partial Index trên invoice_id."
    ),
)
async def confirm_payment(
    payload: PaymentConfirmRequest,
    response: Response,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    payment, is_new = services.confirm_payment(payload)
    if not is_new:
        response.status_code = 200
        return success_response(
            data=payment,
            message="Giao dịch thanh toán đã được ghi nhận trước đó (Idempotent replay)",
            correlation_id=x_correlation_id,
        )
    return success_response(
        data=payment,
        message="Xác nhận thanh toán thành công",
        correlation_id=x_correlation_id,
    )


@router.get(
    "/payments/transaction/{transaction_code}",
    response_model=ApiResponse[PaymentResponse],
    responses={404: {"model": ErrorResponse}},
    summary="Tra cứu giao dịch theo transaction_code",
)
async def get_payment_by_transaction_code(
    transaction_code: str,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    payment = services.get_payment_by_transaction_code(transaction_code)
    return success_response(
        data=payment,
        message="Lấy thông tin giao dịch thành công",
        correlation_id=x_correlation_id,
    )


@router.get(
    "/payments/invoice/{invoice_id}/success",
    response_model=ApiResponse[PaymentResponse],
    responses={404: {"model": ErrorResponse}},
    summary="Tra cứu giao dịch SUCCESS theo invoice_id",
)
async def get_success_payment_by_invoice(
    invoice_id: str,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    payment = services.get_success_payment_by_invoice(invoice_id)
    return success_response(
        data=payment,
        message="Lấy thông tin thanh toán thành công của hóa đơn",
        correlation_id=x_correlation_id,
    )


@router.get(
    "/payments/{payment_id}",
    response_model=ApiResponse[PaymentResponse],
    responses={404: {"model": ErrorResponse}},
    summary="Tra cứu giao dịch theo payment_id",
)
async def get_payment(
    payment_id: str,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    payment = services.get_payment(payment_id)
    return success_response(
        data=payment,
        message="Lấy thông tin giao dịch thanh toán thành công",
        correlation_id=x_correlation_id,
    )
