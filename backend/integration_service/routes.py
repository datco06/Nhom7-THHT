"""
API Gateway Routes cho Integration Service (Port 8000).
Đóng vai trò điểm truy cập công khai duy nhất (/api/...) cho Frontend và người dùng,
điều phối luồng nghiệp vụ (Order, Payment) và proxy các truy vấn CRUD đến 4 dịch vụ con.
"""

from typing import Optional
import uuid

from fastapi import APIRouter, Header, Query, Request
from fastapi.responses import JSONResponse

from backend.common.responses import paginated_response, success_response
from backend.integration_service import reconciliation, services, workflow
from backend.integration_service.api_client import call_service
from backend.integration_service.schemas import (
    ConfirmPaymentRequest,
    PlaceOrderRequest,
)

router = APIRouter(prefix="/api", tags=["Integration Gateway"])


def _get_correlation_id(x_correlation_id: Optional[str]) -> str:
    return x_correlation_id or f"corr-{uuid.uuid4().hex[:12]}"


# ==============================================================================
# 1. Dashboard & System Status
# ==============================================================================


@router.get("/dashboard/summary")
async def dashboard_summary(
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    corr_id = _get_correlation_id(x_correlation_id)
    data = await services.get_dashboard_summary(corr_id)
    return success_response(data=data, message="Lấy tổng quan dashboard thành công")


@router.get("/dashboard/recent-orders")
async def dashboard_recent_orders(
    limit: int = Query(default=10, ge=1, le=50),
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    corr_id = _get_correlation_id(x_correlation_id)
    data = await services.get_recent_orders(corr_id, limit=limit)
    return success_response(data=data, message="Lấy danh sách đơn hàng gần đây thành công")


@router.get("/dashboard/services-status")
async def dashboard_services_status():
    data = await services.get_services_status()
    return success_response(data=data, message="Kiểm tra trạng thái các dịch vụ thành công")


# ==============================================================================
# 2. Customers Proxy (Sales Service - 8001)
# ==============================================================================


@router.get("/customers")
async def list_customers(
    request: Request,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    corr_id = _get_correlation_id(x_correlation_id)
    return await call_service(
        target_service="sales_service",
        method="GET",
        endpoint="/internal/customers",
        operation="LIST_CUSTOMERS",
        correlation_id=corr_id,
        params=dict(request.query_params),
        log_enabled=False,
    )


@router.get("/customers/{customer_id}")
async def get_customer(
    customer_id: str,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    corr_id = _get_correlation_id(x_correlation_id)
    return await call_service(
        target_service="sales_service",
        method="GET",
        endpoint=f"/internal/customers/{customer_id}",
        operation="GET_CUSTOMER",
        correlation_id=corr_id,
        log_enabled=False,
    )


@router.post("/customers", status_code=201)
async def create_customer(
    request: Request,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    corr_id = _get_correlation_id(x_correlation_id)
    body = await request.json()
    res = await call_service(
        target_service="sales_service",
        method="POST",
        endpoint="/internal/customers",
        operation="CREATE_CUSTOMER",
        correlation_id=corr_id,
        json_body=body,
    )
    return JSONResponse(status_code=201, content=res)


# ==============================================================================
# 3. Products & Inventory Proxy (Inventory Service - 8002)
# ==============================================================================


@router.get("/products")
async def list_products(
    request: Request,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    corr_id = _get_correlation_id(x_correlation_id)
    return await call_service(
        target_service="inventory_service",
        method="GET",
        endpoint="/internal/products",
        operation="LIST_PRODUCTS",
        correlation_id=corr_id,
        params=dict(request.query_params),
        log_enabled=False,
    )


@router.get("/products/{product_id}")
async def get_product(
    product_id: str,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    corr_id = _get_correlation_id(x_correlation_id)
    return await call_service(
        target_service="inventory_service",
        method="GET",
        endpoint=f"/internal/products/{product_id}",
        operation="GET_PRODUCT",
        correlation_id=corr_id,
        log_enabled=False,
    )


@router.post("/products", status_code=201)
async def create_product(
    request: Request,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    corr_id = _get_correlation_id(x_correlation_id)
    body = await request.json()
    res = await call_service(
        target_service="inventory_service",
        method="POST",
        endpoint="/internal/products",
        operation="CREATE_PRODUCT",
        correlation_id=corr_id,
        json_body=body,
    )
    return JSONResponse(status_code=201, content=res)


@router.get("/inventory/movements")
@router.get("/inventory/logs")
async def list_inventory_logs(
    request: Request,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    corr_id = _get_correlation_id(x_correlation_id)
    return await call_service(
        target_service="inventory_service",
        method="GET",
        endpoint="/internal/stock/movements",
        operation="LIST_INVENTORY_LOGS",
        correlation_id=corr_id,
        params=dict(request.query_params),
        log_enabled=False,
    )


@router.post("/inventory/import")
async def import_inventory(
    request: Request,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    corr_id = _get_correlation_id(x_correlation_id)
    body = await request.json()
    return await call_service(
        target_service="inventory_service",
        method="POST",
        endpoint="/internal/stock/import",
        operation="IMPORT_INVENTORY",
        correlation_id=corr_id,
        json_body=body,
    )


# ==============================================================================
# 4. Orders Workflow & Proxy (Sales Service - 8001)
# ==============================================================================


@router.get("/orders")
async def list_orders(
    request: Request,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    corr_id = _get_correlation_id(x_correlation_id)
    return await call_service(
        target_service="sales_service",
        method="GET",
        endpoint="/internal/orders",
        operation="LIST_ORDERS",
        correlation_id=corr_id,
        params=dict(request.query_params),
        log_enabled=False,
    )


@router.get("/orders/{order_id}")
async def get_order(
    order_id: str,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    corr_id = _get_correlation_id(x_correlation_id)
    return await call_service(
        target_service="sales_service",
        method="GET",
        endpoint=f"/internal/orders/{order_id}",
        operation="GET_ORDER",
        correlation_id=corr_id,
        log_enabled=False,
    )


@router.post("/orders", status_code=201)
async def create_order(
    payload: PlaceOrderRequest,
    idempotency_key: Optional[str] = Header(default=None, alias="Idempotency-Key"),
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    corr_id = _get_correlation_id(x_correlation_id)
    status_code, body = await workflow.execute_place_order(
        payload=payload,
        correlation_id=corr_id,
        idempotency_key=idempotency_key,
    )
    return JSONResponse(status_code=status_code, content=body)


@router.post("/orders/{order_id}/cancel")
async def cancel_order(
    order_id: str,
    request: Request,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    corr_id = _get_correlation_id(x_correlation_id)
    try:
        body = await request.json()
    except Exception:
        body = {}
    return await call_service(
        target_service="sales_service",
        method="POST",
        endpoint=f"/internal/orders/{order_id}/cancel",
        operation="CANCEL_ORDER",
        correlation_id=corr_id,
        json_body=body,
    )


# ==============================================================================
# 5. Invoices Proxy (Invoice Service - 8003)
# ==============================================================================


@router.get("/invoices")
async def list_invoices(
    request: Request,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    corr_id = _get_correlation_id(x_correlation_id)
    return await call_service(
        target_service="invoice_service",
        method="GET",
        endpoint="/internal/invoices",
        operation="LIST_INVOICES",
        correlation_id=corr_id,
        params=dict(request.query_params),
        log_enabled=False,
    )


@router.get("/invoices/{invoice_id}")
async def get_invoice(
    invoice_id: str,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    corr_id = _get_correlation_id(x_correlation_id)
    return await call_service(
        target_service="invoice_service",
        method="GET",
        endpoint=f"/internal/invoices/{invoice_id}",
        operation="GET_INVOICE",
        correlation_id=corr_id,
        log_enabled=False,
    )


# ==============================================================================
# 6. Payments Workflow & Proxy (Payment Service - 8004)
# ==============================================================================


@router.get("/payments")
async def list_payments(
    request: Request,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    corr_id = _get_correlation_id(x_correlation_id)
    return await call_service(
        target_service="payment_service",
        method="GET",
        endpoint="/internal/payments",
        operation="LIST_PAYMENTS",
        correlation_id=corr_id,
        params=dict(request.query_params),
        log_enabled=False,
    )


@router.get("/payments/{payment_id}")
async def get_payment(
    payment_id: str,
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    corr_id = _get_correlation_id(x_correlation_id)
    return await call_service(
        target_service="payment_service",
        method="GET",
        endpoint=f"/internal/payments/{payment_id}",
        operation="GET_PAYMENT",
        correlation_id=corr_id,
        log_enabled=False,
    )


@router.post("/payments/confirm", status_code=200)
async def confirm_payment(
    payload: ConfirmPaymentRequest,
    idempotency_key: Optional[str] = Header(default=None, alias="Idempotency-Key"),
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    corr_id = _get_correlation_id(x_correlation_id)
    status_code, body = await workflow.execute_confirm_payment(
        payload=payload,
        correlation_id=corr_id,
        idempotency_key=idempotency_key,
    )
    return JSONResponse(status_code=status_code, content=body)


# ==============================================================================
# 7. Integration Logs & Workflows Observability
# ==============================================================================


@router.get("/integration/logs")
async def list_integration_logs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    target_service: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    correlation_id: Optional[str] = Query(default=None),
):
    items, total_items = services.list_integration_logs(
        page=page,
        page_size=page_size,
        target_service=target_service,
        status=status,
        correlation_id=correlation_id,
    )
    return paginated_response(
        items=items,
        page=page,
        page_size=page_size,
        total_items=total_items,
        message="Lấy danh sách integration logs thành công",
    )


@router.get("/integration/logs/{log_id}")
async def get_integration_log(log_id: int):
    data = services.get_integration_log(log_id)
    return success_response(data=data, message="Lấy chi tiết integration log thành công")


@router.get("/integration/workflows")
async def list_workflows(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status: Optional[str] = Query(default=None),
    workflow_type: Optional[str] = Query(default=None),
):
    items, total_items = services.list_workflows(
        page=page,
        page_size=page_size,
        status=status,
        workflow_type=workflow_type,
    )
    return paginated_response(
        items=items,
        page=page,
        page_size=page_size,
        total_items=total_items,
        message="Lấy danh sách workflows thành công",
    )


@router.get("/integration/workflows/{workflow_id}")
async def get_workflow(workflow_id: str):
    data = services.get_workflow(workflow_id)
    return success_response(data=data, message="Lấy chi tiết workflow thành công")


@router.post("/integration/workflows/recover")
async def recover_workflows():
    results = await workflow.recover_all_incomplete()
    return success_response(
        data={"recovered_count": len(results), "results": results},
        message="Chạy khôi phục workflow hoàn tất",
    )


@router.get("/integration/statistics")
async def get_integration_statistics():
    data = services.get_integration_statistics()
    return success_response(data=data, message="Lấy thống kê tích hợp thành công")


@router.get("/integration/reconcile")
async def reconcile_data(
    order_id: Optional[str] = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    x_correlation_id: Optional[str] = Header(default=None, alias="X-Correlation-ID"),
):
    corr_id = _get_correlation_id(x_correlation_id)
    if order_id:
        data = await reconciliation.reconcile_order(order_id=order_id, correlation_id=corr_id)
    else:
        data = await reconciliation.reconcile_system(correlation_id=corr_id, limit=limit)
    return success_response(data=data, message="Đối soát dữ liệu hoàn tất")
