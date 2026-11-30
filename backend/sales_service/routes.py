"""
routes.py – Internal REST API endpoints cho Sales Service.

Trách nhiệm:
    - Cung cấp các Internal API quản lý khách hàng và đơn hàng dưới prefix /internal.
    - Tiếp nhận HTTP request, gọi services.py xử lý và trả về Envelope chuẩn hóa.
    - Hỗ trợ truyền X-Correlation-ID và Idempotency-Key qua HTTP Headers.
"""

from typing import Optional
from fastapi import APIRouter, Header, Query, Response

from backend.common.constants import OrderStatus
from backend.common.responses import paginated_response, success_response
from backend.common.schemas import ApiResponse, ErrorResponse, PaginatedData

from . import services
from .schemas import (
    CustomerCreate,
    CustomerResponse,
    CustomerUpdate,
    InternalOrderCreate,
    OrderResponse,
    OrderStatusUpdate,
    SalesSummaryResponse,
)

router = APIRouter(prefix="/internal", tags=["Sales Internal API"])


# =============================================================================
# CUSTOMER INTERNAL ENDPOINTS
# =============================================================================

@router.get(
    "/customers",
    response_model=ApiResponse[PaginatedData[CustomerResponse]],
    summary="Lấy danh sách khách hàng",
    description="Lấy danh sách khách hàng có phân trang, tìm kiếm theo mã/tên/số điện thoại và lọc trạng thái hoạt động.",
)
async def list_customers(
    page: int = Query(default=1, ge=1, description="Số trang (bắt đầu từ 1)"),
    page_size: int = Query(default=20, ge=1, le=100, description="Số bản ghi mỗi trang (tối đa 100)"),
    search: Optional[str] = Query(default=None, description="Tìm kiếm theo customer_id, name hoặc phone"),
    is_active: Optional[int] = Query(default=None, ge=0, le=1, description="Lọc trạng thái (1: hoạt động, 0: ngừng)"),
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    items, total_items = services.list_customers(
        page=page,
        page_size=page_size,
        search=search,
        is_active=is_active,
    )
    return paginated_response(
        items=items,
        page=page,
        page_size=page_size,
        total_items=total_items,
        message="Lấy danh sách khách hàng thành công",
        correlation_id=x_correlation_id,
    )


@router.post(
    "/customers",
    status_code=201,
    response_model=ApiResponse[CustomerResponse],
    responses={422: {"model": ErrorResponse}},
    summary="Tạo khách hàng mới",
    description="Tạo hồ sơ khách hàng mới với customer_id được sinh tự động duy nhất.",
)
async def create_customer(
    payload: CustomerCreate,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    customer = services.create_customer(payload)
    return success_response(
        data=customer,
        message="Tạo khách hàng thành công",
        correlation_id=x_correlation_id,
    )


@router.get(
    "/customers/{customer_id}",
    response_model=ApiResponse[CustomerResponse],
    responses={404: {"model": ErrorResponse}},
    summary="Lấy chi tiết khách hàng",
    description="Tra cứu thông tin chi tiết một khách hàng theo customer_id.",
)
async def get_customer(
    customer_id: str,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    customer = services.get_customer(customer_id)
    return success_response(
        data=customer,
        message="Lấy thông tin khách hàng thành công",
        correlation_id=x_correlation_id,
    )


@router.patch(
    "/customers/{customer_id}",
    response_model=ApiResponse[CustomerResponse],
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
    summary="Cập nhật thông tin khách hàng",
    description="Cập nhật một phần thông tin khách hàng (không cho phép thay đổi customer_id).",
)
async def update_customer(
    customer_id: str,
    payload: CustomerUpdate,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    customer = services.update_customer(customer_id, payload)
    return success_response(
        data=customer,
        message="Cập nhật khách hàng thành công",
        correlation_id=x_correlation_id,
    )


# =============================================================================
# ORDER INTERNAL ENDPOINTS
# =============================================================================

@router.get(
    "/orders/summary",
    response_model=ApiResponse[SalesSummaryResponse],
    summary="Thống kê tổng quan Sales",
    description="Cung cấp số lượng đơn hàng theo trạng thái, tổng giá trị đơn hợp lệ và các đơn hàng gần nhất.",
)
async def get_orders_summary(
    recent_limit: int = Query(default=5, ge=1, le=20, description="Số đơn hàng gần nhất cần lấy"),
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    summary = services.get_sales_summary(recent_limit=recent_limit)
    return success_response(
        data=summary,
        message="Lấy thống kê bán hàng thành công",
        correlation_id=x_correlation_id,
    )


@router.get(
    "/orders",
    response_model=ApiResponse[PaginatedData[OrderResponse]],
    summary="Lấy danh sách đơn hàng",
    description="Tra cứu danh sách đơn hàng có phân trang và hỗ trợ lọc theo mã đơn, khách hàng, trạng thái, ngày tạo.",
)
async def list_orders(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    order_id: Optional[str] = Query(default=None, description="Lọc theo mã đơn hàng"),
    customer_id: Optional[str] = Query(default=None, description="Lọc theo mã khách hàng"),
    status: Optional[OrderStatus] = Query(default=None, description="Lọc theo trạng thái đơn hàng"),
    from_date: Optional[str] = Query(default=None, description="Từ thời điểm (ISO 8601 UTC)"),
    to_date: Optional[str] = Query(default=None, description="Đến thời điểm (ISO 8601 UTC)"),
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    items, total_items = services.list_orders(
        page=page,
        page_size=page_size,
        order_id=order_id,
        customer_id=customer_id,
        status=status.value if status else None,
        from_date=from_date,
        to_date=to_date,
    )
    return paginated_response(
        items=items,
        page=page,
        page_size=page_size,
        total_items=total_items,
        message="Lấy danh sách đơn hàng thành công",
        correlation_id=x_correlation_id,
    )


@router.post(
    "/orders",
    status_code=201,
    response_model=ApiResponse[OrderResponse],
    responses={
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
    summary="Tạo đơn hàng nội bộ",
    description=(
        "Tạo đơn hàng mới với trạng thái PENDING cùng toàn bộ chi tiết sản phẩm trong 1 transaction nguyên tử. "
        "Hỗ trợ chống xử lý lặp qua order_id hoặc Idempotency-Key."
    ),
)
async def create_order(
    payload: InternalOrderCreate,
    response: Response,
    idempotency_key: Optional[str] = Header(default=None, alias="Idempotency-Key"),
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    order, is_newly_created = services.create_order(
        payload=payload,
        idempotency_key=idempotency_key,
    )
    if not is_newly_created:
        response.status_code = 200
        return success_response(
            data=order,
            message="Đơn hàng đã được tạo trước đó (Idempotent replay)",
            correlation_id=x_correlation_id,
        )

    return success_response(
        data=order,
        message="Tạo đơn hàng thành công",
        correlation_id=x_correlation_id,
    )


@router.get(
    "/orders/{order_id}",
    response_model=ApiResponse[OrderResponse],
    responses={404: {"model": ErrorResponse}},
    summary="Lấy chi tiết đơn hàng",
    description="Tra cứu thông tin đơn hàng kèm thông tin khách hàng và danh sách dòng sản phẩm.",
)
async def get_order(
    order_id: str,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    order = services.get_order(order_id)
    return success_response(
        data=order,
        message="Lấy chi tiết đơn hàng thành công",
        correlation_id=x_correlation_id,
    )


@router.patch(
    "/orders/{order_id}/status",
    response_model=ApiResponse[OrderResponse],
    responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
    summary="Cập nhật trạng thái đơn hàng nội bộ",
    description="Cập nhật trạng thái đơn hàng theo sơ đồ chuyển trạng thái hợp lệ.",
)
async def update_order_status(
    order_id: str,
    payload: OrderStatusUpdate,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    order = services.update_order_status(order_id, payload)
    return success_response(
        data=order,
        message="Cập nhật trạng thái đơn hàng thành công",
        correlation_id=x_correlation_id,
    )
