"""
routes.py – Internal REST API endpoints cho Invoice Service.

Trách nhiệm:
    - Cung cấp các Internal API tạo hóa đơn, tra cứu theo invoice_id/order_id,
      cập nhật trạng thái thanh toán (UNPAID -> PAID), hủy hóa đơn và thống kê.
    - Trả về chuẩn Envelope ApiResponse / PaginatedData / ErrorResponse.
"""

from typing import Optional
from fastapi import APIRouter, Header, Query, Response

from backend.common.constants import InvoicePaymentStatus, InvoiceStatus
from backend.common.responses import paginated_response, success_response
from backend.common.schemas import ApiResponse, ErrorResponse, PaginatedData

from . import services
from .schemas import (
    InvoiceCancelRequest,
    InvoiceCreate,
    InvoicePaymentStatusUpdate,
    InvoiceResponse,
    InvoiceSummaryResponse,
)

router = APIRouter(prefix="/internal", tags=["Invoice Internal API"])


@router.get(
    "/invoices/summary",
    response_model=ApiResponse[InvoiceSummaryResponse],
    summary="Thống kê tổng quan hóa đơn",
    description="Tổng hợp số lượng và giá trị hóa đơn theo trạng thái hiệu lực và thanh toán.",
)
async def get_invoice_summary(
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    summary = services.get_invoice_summary()
    return success_response(
        data=summary,
        message="Lấy thống kê hóa đơn thành công",
        correlation_id=x_correlation_id,
    )


@router.get(
    "/invoices",
    response_model=ApiResponse[PaginatedData[InvoiceResponse]],
    summary="Lấy danh sách hóa đơn",
    description="Tra cứu danh sách hóa đơn có phân trang và lọc theo mã hóa đơn, đơn hàng, khách hàng, trạng thái, ngày tạo.",
)
async def list_invoices(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    invoice_id: Optional[str] = Query(default=None),
    order_id: Optional[str] = Query(default=None),
    customer_id: Optional[str] = Query(default=None),
    payment_status: Optional[InvoicePaymentStatus] = Query(default=None),
    invoice_status: Optional[InvoiceStatus] = Query(default=None),
    from_date: Optional[str] = Query(default=None),
    to_date: Optional[str] = Query(default=None),
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    items, total_items = services.list_invoices(
        page=page,
        page_size=page_size,
        invoice_id=invoice_id,
        order_id=order_id,
        customer_id=customer_id,
        payment_status=payment_status.value if payment_status else None,
        invoice_status=invoice_status.value if invoice_status else None,
        from_date=from_date,
        to_date=to_date,
    )
    return paginated_response(
        items=items,
        page=page,
        page_size=page_size,
        total_items=total_items,
        message="Lấy danh sách hóa đơn thành công",
        correlation_id=x_correlation_id,
    )


@router.post(
    "/invoices",
    status_code=201,
    response_model=ApiResponse[InvoiceResponse],
    responses={409: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
    summary="Tạo hóa đơn mới từ đơn hàng",
    description="Tạo hóa đơn UNPAID/ACTIVE cho order_id. Chống tạo trùng lặp qua UNIQUE(order_id).",
)
async def create_invoice(
    payload: InvoiceCreate,
    response: Response,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    invoice, is_new = services.create_invoice(payload)
    if not is_new:
        response.status_code = 200
        return success_response(
            data=invoice,
            message="Hóa đơn cho đơn hàng này đã tồn tại (Idempotent replay)",
            correlation_id=x_correlation_id,
        )
    return success_response(
        data=invoice,
        message="Tạo hóa đơn thành công",
        correlation_id=x_correlation_id,
    )


@router.get(
    "/invoices/order/{order_id}",
    response_model=ApiResponse[InvoiceResponse],
    responses={404: {"model": ErrorResponse}},
    summary="Tra cứu hóa đơn theo mã đơn hàng",
)
async def get_invoice_by_order(
    order_id: str,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    invoice = services.get_invoice_by_order_id(order_id)
    return success_response(
        data=invoice,
        message="Lấy thông tin hóa đơn theo đơn hàng thành công",
        correlation_id=x_correlation_id,
    )


@router.get(
    "/invoices/{invoice_id}",
    response_model=ApiResponse[InvoiceResponse],
    responses={404: {"model": ErrorResponse}},
    summary="Tra cứu hóa đơn theo mã hóa đơn",
)
async def get_invoice(
    invoice_id: str,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    invoice = services.get_invoice(invoice_id)
    return success_response(
        data=invoice,
        message="Lấy thông tin hóa đơn thành công",
        correlation_id=x_correlation_id,
    )


@router.patch(
    "/invoices/{invoice_id}/payment-status",
    response_model=ApiResponse[InvoiceResponse],
    responses={
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
    summary="Cập nhật trạng thái thanh toán hóa đơn (UNPAID -> PAID)",
)
async def update_payment_status(
    invoice_id: str,
    payload: InvoicePaymentStatusUpdate,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    invoice, is_updated = services.update_payment_status(invoice_id, payload)
    msg = (
        "Cập nhật trạng thái thanh toán hóa đơn thành công"
        if is_updated
        else "Hóa đơn đã ở trạng thái tương ứng trước đó"
    )
    return success_response(
        data=invoice,
        message=msg,
        correlation_id=x_correlation_id,
    )


@router.post(
    "/invoices/{invoice_id}/cancel",
    response_model=ApiResponse[InvoiceResponse],
    responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
    summary="Hủy hóa đơn (chỉ cho phép khi đang UNPAID)",
)
async def cancel_invoice(
    invoice_id: str,
    payload: Optional[InvoiceCancelRequest] = None,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    invoice, is_cancelled = services.cancel_invoice(invoice_id, payload)
    msg = "Hủy hóa đơn thành công" if is_cancelled else "Hóa đơn đã được hủy trước đó"
    return success_response(
        data=invoice,
        message=msg,
        correlation_id=x_correlation_id,
    )
