"""
routes.py – Internal REST API endpoints cho Inventory Service.

Trách nhiệm:
    - Cung cấp các Internal API quản lý sản phẩm, kiểm tra tồn kho, nhập/xuất/hoàn kho,
      tra cứu lịch sử biến động và thống kê kho dưới prefix /internal.
    - Trả về chuẩn Envelope ApiResponse / PaginatedData / ErrorResponse.
"""

from typing import Optional
from fastapi import APIRouter, Header, Query

from backend.common.constants import StockMovementType
from backend.common.responses import paginated_response, success_response
from backend.common.schemas import ApiResponse, ErrorResponse, PaginatedData

from . import services
from .schemas import (
    InventorySummaryResponse,
    ProductCreate,
    ProductResponse,
    ProductUpdate,
    StockCheckRequest,
    StockCheckResponse,
    StockExportRequest,
    StockImportRequest,
    StockMovementResponse,
    StockOperationResponse,
    StockRestoreRequest,
)

router = APIRouter(prefix="/internal", tags=["Inventory Internal API"])


# =============================================================================
# PRODUCT INTERNAL ENDPOINTS
# =============================================================================

@router.get(
    "/products",
    response_model=ApiResponse[PaginatedData[ProductResponse]],
    summary="Lấy danh mục sản phẩm",
    description="Tra cứu sản phẩm có phân trang, tìm kiếm theo mã/SKU/tên và lọc theo danh mục, trạng thái tồn kho.",
)
async def list_products(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: Optional[str] = Query(default=None, description="Tìm theo product_id, sku hoặc name"),
    category: Optional[str] = Query(default=None, description="Lọc theo danh mục"),
    is_active: Optional[int] = Query(default=None, ge=0, le=1),
    stock_status: Optional[str] = Query(
        default=None,
        description="Lọc trạng thái tồn: IN_STOCK | LOW_STOCK | OUT_OF_STOCK",
    ),
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    items, total_items = services.list_products(
        page=page,
        page_size=page_size,
        search=search,
        category=category,
        is_active=is_active,
        stock_status=stock_status,
    )
    return paginated_response(
        items=items,
        page=page,
        page_size=page_size,
        total_items=total_items,
        message="Lấy danh mục sản phẩm thành công",
        correlation_id=x_correlation_id,
    )


@router.post(
    "/products",
    status_code=201,
    response_model=ApiResponse[ProductResponse],
    responses={409: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
    summary="Thêm sản phẩm mới",
    description="Tạo sản phẩm mới với SKU duy nhất. Nếu nhập tồn đầu kỳ > 0, tự động ghi biến động IMPORT.",
)
async def create_product(
    payload: ProductCreate,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    product = services.create_product(payload)
    return success_response(
        data=product,
        message="Tạo sản phẩm mới thành công",
        correlation_id=x_correlation_id,
    )


@router.get(
    "/products/{product_id}",
    response_model=ApiResponse[ProductResponse],
    responses={404: {"model": ErrorResponse}},
    summary="Lấy chi tiết sản phẩm",
)
async def get_product(
    product_id: str,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    product = services.get_product(product_id)
    return success_response(
        data=product,
        message="Lấy thông tin sản phẩm thành công",
        correlation_id=x_correlation_id,
    )


@router.patch(
    "/products/{product_id}",
    response_model=ApiResponse[ProductResponse],
    responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
    summary="Cập nhật thông tin sản phẩm",
    description="Cập nhật thông tin sản phẩm (từ chối nếu gửi kèm stock_quantity).",
)
async def update_product(
    product_id: str,
    payload: ProductUpdate,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    product = services.update_product(product_id, payload)
    return success_response(
        data=product,
        message="Cập nhật sản phẩm thành công",
        correlation_id=x_correlation_id,
    )


# =============================================================================
# STOCK OPERATIONS INTERNAL ENDPOINTS
# =============================================================================

@router.get(
    "/stock/summary",
    response_model=ApiResponse[InventorySummaryResponse],
    summary="Thống kê kho hàng",
    description="Tổng hợp số mã sản phẩm, tổng số lượng tồn kho, số sản phẩm hết/sắp hết hàng.",
)
async def get_inventory_summary(
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    summary = services.get_inventory_summary()
    return success_response(
        data=summary,
        message="Lấy thống kê kho hàng thành công",
        correlation_id=x_correlation_id,
    )


@router.post(
    "/stock/check",
    response_model=ApiResponse[StockCheckResponse],
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
    summary="Kiểm tra khả năng đáp ứng tồn kho",
    description="Kiểm tra tồn kho nhiều sản phẩm (tự động gộp dòng trùng product_id). Không làm thay đổi tồn kho.",
)
async def check_stock(
    payload: StockCheckRequest,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    result = services.check_stock(payload)
    return success_response(
        data=result,
        message="Kiểm tra tồn kho thành công",
        correlation_id=x_correlation_id,
    )


@router.post(
    "/stock/import",
    response_model=ApiResponse[StockOperationResponse],
    responses={
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
    summary="Nhập kho",
    description="Nhập thêm hàng vào kho và ghi nhận biến động IMPORT (Idempotent theo operation_id).",
)
async def import_stock(
    payload: StockImportRequest,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    result, is_new = services.import_stock(payload)
    msg = "Nhập kho thành công" if is_new else "Thao tác nhập kho đã được thực hiện trước đó (Idempotent replay)"
    return success_response(
        data=result,
        message=msg,
        correlation_id=x_correlation_id,
    )


@router.post(
    "/stock/export",
    response_model=ApiResponse[StockOperationResponse],
    responses={
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
    summary="Xuất kho nguyên tử",
    description="Xuất kho nhiều sản phẩm trong 1 transaction nguyên tử, chống bán vượt tồn kho và chống xử lý lặp.",
)
async def export_stock(
    payload: StockExportRequest,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    result, is_new = services.export_stock(payload)
    msg = "Xuất kho thành công" if is_new else "Thao tác xuất kho đã được thực hiện trước đó (Idempotent replay)"
    return success_response(
        data=result,
        message=msg,
        correlation_id=x_correlation_id,
    )


@router.post(
    "/stock/restore",
    response_model=ApiResponse[StockOperationResponse],
    responses={
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
    summary="Hoàn kho (Saga Compensation)",
    description="Hoàn lại tồn kho khi giao dịch liên phân hệ cần bồi hoàn. Chống hoàn vượt số đã xuất và chống hoàn lặp.",
)
async def restore_stock(
    payload: StockRestoreRequest,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    result, is_new = services.restore_stock(payload)
    msg = "Hoàn kho thành công" if is_new else "Thao tác hoàn kho đã được thực hiện trước đó (Idempotent replay)"
    return success_response(
        data=result,
        message=msg,
        correlation_id=x_correlation_id,
    )


@router.get(
    "/stock/movements",
    response_model=ApiResponse[PaginatedData[StockMovementResponse]],
    summary="Tra cứu lịch sử biến động kho",
    description="Lấy lịch sử nhập, xuất, hoàn kho có phân trang và lọc theo sản phẩm, đơn hàng, operation_id, loại biến động.",
)
async def list_movements(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    product_id: Optional[str] = Query(default=None),
    order_id: Optional[str] = Query(default=None),
    operation_id: Optional[str] = Query(default=None),
    movement_type: Optional[StockMovementType] = Query(default=None),
    from_date: Optional[str] = Query(default=None),
    to_date: Optional[str] = Query(default=None),
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    items, total_items = services.list_movements(
        page=page,
        page_size=page_size,
        product_id=product_id,
        order_id=order_id,
        operation_id=operation_id,
        movement_type=movement_type.value if movement_type else None,
        from_date=from_date,
        to_date=to_date,
    )
    return paginated_response(
        items=items,
        page=page,
        page_size=page_size,
        total_items=total_items,
        message="Lấy lịch sử biến động kho thành công",
        correlation_id=x_correlation_id,
    )


@router.get(
    "/stock/operations/{operation_id}",
    response_model=ApiResponse[StockOperationResponse],
    responses={404: {"model": ErrorResponse}},
    summary="Tra cứu kết quả thao tác theo operation_id",
    description="Tra cứu các bản ghi biến động kho của một operation_id (hỗ trợ khôi phục khi timeout).",
)
async def get_operation(
    operation_id: str,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    result = services.get_operation(operation_id)
    return success_response(
        data=result,
        message="Tra cứu thao tác kho thành công",
        correlation_id=x_correlation_id,
    )
