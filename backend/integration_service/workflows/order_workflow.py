"""
order_workflow.py – Điều phối quy trình tạo đơn hàng tích hợp (Saga Orchestration).

Luồng thực thi:
    1. Kiểm tra Idempotency-Key.
    2. Kiểm tra khách hàng (Sales Service).
    3. Kiểm tra tồn kho & lấy giá snapshot (Inventory Service).
    4. Tính tổng tiền (VNĐ) và tạo đơn hàng PENDING -> PROCESSING (Sales Service).
    5. Xuất kho nguyên tử với operation_id ổn định (Inventory Service).
    6. Lập hóa đơn UNPAID (Invoice Service). Nếu lỗi chắc chắn -> Compensation hoàn kho.
    7. Xác nhận đơn hàng CONFIRMED (Sales Service).
    8. Lưu kết quả hoàn tất và trả PlaceOrderResponseData.
"""

import uuid
from pathlib import Path
from typing import Any, Optional

from backend.common.constants import ErrorCode, OrderStatus, WorkflowStatus
from backend.common.database_utils import get_db_connection, transaction
from backend.common.exceptions import (
    BusinessRuleException,
    CustomerInactiveException,
    InsufficientStockException,
    MiniERPBaseException,
    ServiceTimeoutException,
    WorkflowFailedException,
)
from backend.common.utils import utc_now_iso

from ..api_client import call_service
from ..config import settings
from ..repositories import WorkflowStateRepository
from ..schemas import PlaceOrderRequest
from ..services import complete_idempotency, reserve_idempotency
from .compensation import compensate_order_creation


def _save_workflow_step(
    workflow_id: str,
    step: str,
    status: str,
    invoice_id: Optional[str] = None,
    last_error: Optional[str] = None,
    db_path: Optional[Path | str] = None,
) -> None:
    target_db = Path(db_path) if db_path else settings.database_path
    with get_db_connection(target_db) as conn:
        with transaction(conn):
            WorkflowStateRepository.update_workflow(
                conn=conn,
                workflow_id=workflow_id,
                current_step=step,
                status=status,
                invoice_id=invoice_id,
                last_error=last_error,
                updated_at=utc_now_iso(),
            )


async def execute_place_order(
    payload: PlaceOrderRequest,
    correlation_id: str,
    idempotency_key: Optional[str] = None,
    db_path: Optional[Path | str] = None,
) -> tuple[int, dict[str, Any]]:
    """
    Thực thi toàn bộ workflow tạo đơn hàng tích hợp.
    Returns: (http_status_code, ApiResponse dict)
    """
    endpoint = "POST /api/orders"
    payload_dict = payload.model_dump()

    # 1. Kiểm tra Idempotency-Key
    cached = reserve_idempotency(
        idempotency_key=idempotency_key,
        endpoint=endpoint,
        payload=payload_dict,
        db_path=db_path,
    )
    if cached is not None:
        return cached

    # Kiểm tra trùng product_id trong request
    seen_pids: set[str] = set()
    for item in payload.items:
        if item.product_id in seen_pids:
            raise BusinessRuleException(
                message="Danh sách sản phẩm không được chứa mã sản phẩm trùng lặp.",
                error_code=ErrorCode.VALIDATION_ERROR.value,
                details={"duplicate_product_id": item.product_id},
            )
        seen_pids.add(item.product_id)

    order_id = f"ORD-{uuid.uuid4().hex[:8].upper()}"
    workflow_id = f"WF-{uuid.uuid4().hex[:8].upper()}"
    export_op_id = f"EXP-{order_id}"
    target_db = Path(db_path) if db_path else settings.database_path
    now = utc_now_iso()

    # Khởi tạo workflow_states bền vững
    with get_db_connection(target_db) as conn:
        with transaction(conn):
            WorkflowStateRepository.create_workflow(
                conn=conn,
                data={
                    "workflow_id": workflow_id,
                    "correlation_id": correlation_id,
                    "order_id": order_id,
                    "invoice_id": None,
                    "workflow_type": "PLACE_ORDER_WORKFLOW",
                    "current_step": "CHECK_CUSTOMER",
                    "status": WorkflowStatus.RUNNING.value,
                    "retry_count": 0,
                    "last_error": None,
                    "created_at": now,
                    "updated_at": now,
                },
            )

    try:
        # 2. Kiểm tra khách hàng
        cust_res = await call_service(
            target_service="sales_service",
            method="GET",
            endpoint=f"/internal/customers/{payload.customer_id}",
            operation="check_customer",
            correlation_id=correlation_id,
            order_id=order_id,
        )
        customer = cust_res["data"]
        if customer.get("is_active") != 1:
            raise CustomerInactiveException(payload.customer_id)

        # 3. Kiểm tra tồn kho & lấy giá snapshot
        _save_workflow_step(workflow_id, "CHECK_STOCK", WorkflowStatus.RUNNING.value, db_path=db_path)
        stock_res = await call_service(
            target_service="inventory_service",
            method="POST",
            endpoint="/internal/stock/check",
            operation="check_stock",
            correlation_id=correlation_id,
            order_id=order_id,
            json_body={"items": [{"product_id": i.product_id, "quantity": i.quantity} for i in payload.items]},
        )
        stock_data = stock_res["data"]
        if not stock_data.get("is_all_sufficient", False):
            for r in stock_data.get("results", []):
                if not r.get("is_sufficient"):
                    raise InsufficientStockException(
                        product_id=r["product_id"],
                        requested=r["requested_quantity"],
                        available=r["available_quantity"],
                    )

        # 4. Chuẩn bị danh sách item với giá snapshot & kiểm tra tổng tiền > 0
        snapshot_items: list[dict[str, Any]] = []
        total_amount = 0
        for r in stock_data["results"]:
            unit_price = r["unit_price"]
            qty = r["requested_quantity"]
            total_amount += unit_price * qty
            snapshot_items.append(
                {
                    "product_id": r["product_id"],
                    "product_name": r["product_name"],
                    "quantity": qty,
                    "unit_price": unit_price,
                }
            )

        if total_amount <= 0:
            raise BusinessRuleException(
                message="Hệ thống chưa hỗ trợ đặt đơn hàng có tổng giá trị 0 VNĐ.",
                error_code=ErrorCode.VALIDATION_ERROR.value,
                details={"total_amount": total_amount},
            )

        # 5. Tạo đơn hàng PENDING tại Sales Service
        _save_workflow_step(workflow_id, "CREATE_ORDER", WorkflowStatus.RUNNING.value, db_path=db_path)
        order_res = await call_service(
            target_service="sales_service",
            method="POST",
            endpoint="/internal/orders",
            operation="create_order",
            correlation_id=correlation_id,
            order_id=order_id,
            json_body={
                "order_id": order_id,
                "customer_id": payload.customer_id,
                "items": snapshot_items,
                "note": payload.note,
            },
        )
        order_data = order_res["data"]

        # Chuyển trạng thái đơn hàng sang PROCESSING
        await call_service(
            target_service="sales_service",
            method="PATCH",
            endpoint=f"/internal/orders/{order_id}/status",
            operation="mark_order_processing",
            correlation_id=correlation_id,
            order_id=order_id,
            json_body={"status": OrderStatus.PROCESSING.value},
        )

        # 6. Xuất kho nguyên tử tại Inventory Service
        _save_workflow_step(workflow_id, "EXPORT_STOCK", WorkflowStatus.RUNNING.value, db_path=db_path)
        try:
            await call_service(
                target_service="inventory_service",
                method="POST",
                endpoint="/internal/stock/export",
                operation="export_stock",
                correlation_id=correlation_id,
                order_id=order_id,
                json_body={
                    "operation_id": export_op_id,
                    "order_id": order_id,
                    "items": [{"product_id": i["product_id"], "quantity": i["quantity"]} for i in snapshot_items],
                    "reason": f"Xuất kho cho đơn hàng {order_id}",
                },
            )
        except ServiceTimeoutException:
            # Timeout: không mặc định thất bại, tra cứu kết quả theo operation_id
            await call_service(
                target_service="inventory_service",
                method="GET",
                endpoint=f"/internal/stock/operations/{export_op_id}",
                operation="verify_export_after_timeout",
                correlation_id=correlation_id,
                order_id=order_id,
            )
        except MiniERPBaseException as exp_err:
            # Lỗi chắc chắn khi xuất kho (ví dụ hết hàng do cạnh tranh) -> cập nhật đơn REJECTED
            await call_service(
                target_service="sales_service",
                method="PATCH",
                endpoint=f"/internal/orders/{order_id}/status",
                operation="reject_order_insufficient_stock",
                correlation_id=correlation_id,
                order_id=order_id,
                json_body={"status": OrderStatus.REJECTED.value, "note": exp_err.message},
            )
            raise

        # 7. Lập hóa đơn UNPAID tại Invoice Service
        _save_workflow_step(workflow_id, "CREATE_INVOICE", WorkflowStatus.RUNNING.value, db_path=db_path)
        invoice_data: Optional[dict[str, Any]] = None
        try:
            inv_res = await call_service(
                target_service="invoice_service",
                method="POST",
                endpoint="/internal/invoices",
                operation="create_invoice",
                correlation_id=correlation_id,
                order_id=order_id,
                json_body={
                    "order_id": order_id,
                    "customer_id": payload.customer_id,
                    "total_amount": order_data["total_amount"],
                },
            )
            invoice_data = inv_res["data"]
        except ServiceTimeoutException:
            # Timeout: tra cứu hóa đơn theo order_id trước khi quyết định bồi hoàn
            try:
                inv_lookup = await call_service(
                    target_service="invoice_service",
                    method="GET",
                    endpoint=f"/internal/invoices/order/{order_id}",
                    operation="verify_invoice_after_timeout",
                    correlation_id=correlation_id,
                    order_id=order_id,
                )
                invoice_data = inv_lookup["data"]
            except Exception as verify_err:
                _save_workflow_step(
                    workflow_id,
                    "CREATE_INVOICE_VERIFY",
                    WorkflowStatus.RUNNING.value,
                    last_error=f"Timeout tạo hóa đơn, cần khôi phục: {verify_err}",
                    db_path=db_path,
                )
                raise
        except MiniERPBaseException as inv_err:
            # Invoice Service từ chối chắc chắn -> Kích hoạt Saga Compensation hoàn kho!
            await compensate_order_creation(
                workflow_id=workflow_id,
                correlation_id=correlation_id,
                order_id=order_id,
                items=snapshot_items,
                reason=inv_err.message,
                db_path=db_path,
            )
            raise WorkflowFailedException(
                message=f"Tạo hóa đơn thất bại, hệ thống đã hoàn kho tự động: {inv_err.message}",
                details={"order_id": order_id, "compensated": True},
            ) from inv_err

        invoice_id = invoice_data["invoice_id"]

        # 8. Xác nhận đơn hàng CONFIRMED tại Sales Service
        _save_workflow_step(
            workflow_id,
            "CONFIRM_ORDER",
            WorkflowStatus.RUNNING.value,
            invoice_id=invoice_id,
            db_path=db_path,
        )
        confirmed_res = await call_service(
            target_service="sales_service",
            method="PATCH",
            endpoint=f"/internal/orders/{order_id}/status",
            operation="confirm_order",
            correlation_id=correlation_id,
            order_id=order_id,
            invoice_id=invoice_id,
            json_body={"status": OrderStatus.CONFIRMED.value},
        )
        confirmed_order = confirmed_res["data"]

        # 9. Hoàn tất workflow & lưu Idempotency
        _save_workflow_step(
            workflow_id,
            "COMPLETED",
            WorkflowStatus.COMPLETED.value,
            invoice_id=invoice_id,
            db_path=db_path,
        )

        final_response = {
            "success": True,
            "message": "Tạo đơn hàng thành công",
            "data": {
                "order_id": confirmed_order["order_id"],
                "customer_id": confirmed_order["customer_id"],
                "status": confirmed_order["status"],
                "total_amount": confirmed_order["total_amount"],
                "items": confirmed_order["items"],
                "invoice": {
                    "invoice_id": invoice_id,
                    "payment_status": invoice_data["payment_status"],
                    "total_amount": invoice_data["total_amount"],
                },
            },
            "correlation_id": correlation_id,
        }
        complete_idempotency(idempotency_key, endpoint, 201, final_response, is_success=True, db_path=db_path)
        return 201, final_response

    except MiniERPBaseException as exc:
        _save_workflow_step(
            workflow_id,
            "FAILED",
            WorkflowStatus.FAILED.value,
            last_error=exc.message,
            db_path=db_path,
        )
        err_body = {
            "success": False,
            "message": exc.message,
            "error": {"code": exc.error_code, "details": exc.details},
            "correlation_id": correlation_id,
        }
        if exc.code in (400, 404, 409, 422):
            complete_idempotency(idempotency_key, endpoint, exc.code, err_body, is_success=False, db_path=db_path)
        raise
