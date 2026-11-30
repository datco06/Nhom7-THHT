"""
payment_workflow.py – Điều phối quy trình xác nhận thanh toán tích hợp.

Luồng thực thi:
    1. Kiểm tra Idempotency-Key.
    2. Tra cứu hóa đơn từ Invoice Service (kiểm tra ACTIVE, đối chiếu tổng tiền).
    3. Nếu hóa đơn đã PAID -> kiểm tra Payment Service xem có phải retry cùng transaction_code không.
    4. Gọi Payment Service POST /internal/payments/confirm (xử lý timeout bằng tra cứu transaction_code).
    5. Gọi Invoice Service PATCH /internal/invoices/{id}/payment-status -> PAID.
    6. Gọi Sales Service PATCH /internal/orders/{id}/status -> COMPLETED.
    7. Đánh dấu workflow COMPLETED và lưu Idempotency.
"""

import uuid
from pathlib import Path
from typing import Any, Optional

from backend.common.constants import OrderStatus, WorkflowStatus
from backend.common.database_utils import get_db_connection, transaction
from backend.common.exceptions import (
    InvoiceAlreadyPaidException,
    InvoiceCancelledException,
    MiniERPBaseException,
    PaymentAmountMismatchException,
    ServiceTimeoutException,
)
from backend.common.utils import utc_now_iso

from ..api_client import call_service
from ..config import settings
from ..repositories import WorkflowStateRepository
from ..schemas import ConfirmPaymentRequest
from ..services import complete_idempotency, reserve_idempotency


def _save_payment_wf(
    workflow_id: str,
    step: str,
    status: str,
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
                last_error=last_error,
                updated_at=utc_now_iso(),
            )


async def execute_confirm_payment(
    payload: ConfirmPaymentRequest,
    correlation_id: str,
    idempotency_key: Optional[str] = None,
    db_path: Optional[Path | str] = None,
) -> tuple[int, dict[str, Any]]:
    """
    Thực thi toàn bộ workflow xác nhận thanh toán:
    Payment SUCCESS -> Invoice PAID -> Order COMPLETED.
    """
    endpoint = "POST /api/payments/confirm"
    payload_dict = payload.model_dump()

    cached = reserve_idempotency(
        idempotency_key=idempotency_key,
        endpoint=endpoint,
        payload=payload_dict,
        db_path=db_path,
    )
    if cached is not None:
        return cached

    # 1. Tra cứu hóa đơn có thẩm quyền từ Invoice Service
    inv_res = await call_service(
        target_service="invoice_service",
        method="GET",
        endpoint=f"/internal/invoices/{payload.invoice_id}",
        operation="lookup_invoice_for_payment",
        correlation_id=correlation_id,
        invoice_id=payload.invoice_id,
    )
    invoice = inv_res["data"]
    order_id = invoice["order_id"]

    if invoice["invoice_status"] == "CANCELLED":
        raise InvoiceCancelledException(payload.invoice_id)

    # Nếu hóa đơn đã PAID -> kiểm tra xem có phải retry của chính transaction_code này không
    if invoice["payment_status"] == "PAID":
        try:
            existing_pay = await call_service(
                target_service="payment_service",
                method="GET",
                endpoint=f"/internal/payments/transaction/{payload.transaction_code}",
                operation="verify_existing_payment_retry",
                correlation_id=correlation_id,
                invoice_id=payload.invoice_id,
                order_id=order_id,
            )
            pay_data = existing_pay["data"]
            if pay_data["invoice_id"] == payload.invoice_id and pay_data["amount"] == payload.amount:
                resp = {
                    "success": True,
                    "message": "Giao dịch thanh toán đã được xác nhận trước đó (Idempotent replay)",
                    "data": {
                        "payment_id": pay_data["payment_id"],
                        "invoice_id": payload.invoice_id,
                        "transaction_code": pay_data["transaction_code"],
                        "amount": pay_data["amount"],
                        "payment_status": "PAID",
                        "invoice_status": invoice["invoice_status"],
                        "confirmed_at": pay_data["confirmed_at"],
                    },
                    "correlation_id": correlation_id,
                }
                complete_idempotency(idempotency_key, endpoint, 200, resp, is_success=True, db_path=db_path)
                return 200, resp
        except MiniERPBaseException:
            pass
        raise InvoiceAlreadyPaidException(payload.invoice_id)

    # 2. Kiểm tra khớp số tiền thanh toán
    if payload.amount != invoice["total_amount"]:
        raise PaymentAmountMismatchException(
            invoice_id=payload.invoice_id,
            expected_amount=invoice["total_amount"],
            received_amount=payload.amount,
        )

    workflow_id = f"WF-{uuid.uuid4().hex[:8].upper()}"
    target_db = Path(db_path) if db_path else settings.database_path
    now = utc_now_iso()

    with get_db_connection(target_db) as conn:
        with transaction(conn):
            WorkflowStateRepository.create_workflow(
                conn=conn,
                data={
                    "workflow_id": workflow_id,
                    "correlation_id": correlation_id,
                    "order_id": order_id,
                    "invoice_id": payload.invoice_id,
                    "workflow_type": "CONFIRM_PAYMENT_WORKFLOW",
                    "current_step": "CONFIRM_PAYMENT",
                    "status": WorkflowStatus.RUNNING.value,
                    "retry_count": 0,
                    "last_error": None,
                    "created_at": now,
                    "updated_at": now,
                },
            )

    # 3. Gọi Payment Service ghi nhận giao dịch SUCCESS
    payment_data: dict[str, Any]
    try:
        pay_res = await call_service(
            target_service="payment_service",
            method="POST",
            endpoint="/internal/payments/confirm",
            operation="confirm_payment",
            correlation_id=correlation_id,
            order_id=order_id,
            invoice_id=payload.invoice_id,
            json_body={
                "invoice_id": payload.invoice_id,
                "order_id": order_id,
                "transaction_code": payload.transaction_code,
                "amount": payload.amount,
                "expected_amount": invoice["total_amount"],
                "invoice_status": invoice["invoice_status"],
                "payment_method": payload.payment_method.value,
            },
        )
        payment_data = pay_res["data"]
    except ServiceTimeoutException:
        # Timeout -> Tra cứu theo transaction_code trước khi kết luận
        pay_lookup = await call_service(
            target_service="payment_service",
            method="GET",
            endpoint=f"/internal/payments/transaction/{payload.transaction_code}",
            operation="verify_payment_after_timeout",
            correlation_id=correlation_id,
            order_id=order_id,
            invoice_id=payload.invoice_id,
        )
        payment_data = pay_lookup["data"]
    except MiniERPBaseException as exc:
        _save_payment_wf(workflow_id, "FAILED", WorkflowStatus.FAILED.value, last_error=exc.message, db_path=db_path)
        raise

    # 4. Cập nhật hóa đơn -> PAID (nếu lỗi, giữ workflow RUNNING ở bước SYNC_INVOICE_PAID để recovery)
    _save_payment_wf(workflow_id, "SYNC_INVOICE_PAID", WorkflowStatus.RUNNING.value, db_path=db_path)
    try:
        inv_upd = await call_service(
            target_service="invoice_service",
            method="PATCH",
            endpoint=f"/internal/invoices/{payload.invoice_id}/payment-status",
            operation="sync_invoice_paid",
            correlation_id=correlation_id,
            order_id=order_id,
            invoice_id=payload.invoice_id,
            json_body={
                "payment_status": "PAID",
                "paid_at": payment_data["confirmed_at"],
                "amount": payment_data["amount"],
            },
        )
        updated_invoice = inv_upd["data"]
    except Exception as exc:
        _save_payment_wf(
            workflow_id,
            "SYNC_INVOICE_PAID",
            WorkflowStatus.RUNNING.value,
            last_error=f"Đã thu tiền nhưng chưa đồng bộ hóa đơn: {exc}",
            db_path=db_path,
        )
        raise

    # 5. Hoàn tất đơn hàng -> COMPLETED tại Sales Service
    _save_payment_wf(workflow_id, "COMPLETE_ORDER", WorkflowStatus.RUNNING.value, db_path=db_path)
    try:
        await call_service(
            target_service="sales_service",
            method="PATCH",
            endpoint=f"/internal/orders/{order_id}/status",
            operation="complete_order",
            correlation_id=correlation_id,
            order_id=order_id,
            invoice_id=payload.invoice_id,
            json_body={"status": OrderStatus.COMPLETED.value},
        )
    except Exception as exc:
        _save_payment_wf(
            workflow_id,
            "COMPLETE_ORDER",
            WorkflowStatus.RUNNING.value,
            last_error=f"Hóa đơn đã PAID nhưng chưa chuyển đơn hàng COMPLETED: {exc}",
            db_path=db_path,
        )
        raise

    # 6. Hoàn tất workflow & lưu Idempotency
    _save_payment_wf(workflow_id, "COMPLETED", WorkflowStatus.COMPLETED.value, db_path=db_path)

    final_response = {
        "success": True,
        "message": "Xác nhận thanh toán thành công",
        "data": {
            "payment_id": payment_data["payment_id"],
            "invoice_id": payload.invoice_id,
            "transaction_code": payment_data["transaction_code"],
            "amount": payment_data["amount"],
            "payment_status": updated_invoice["payment_status"],
            "invoice_status": updated_invoice["invoice_status"],
            "confirmed_at": payment_data["confirmed_at"],
        },
        "correlation_id": correlation_id,
    }
    complete_idempotency(idempotency_key, endpoint, 200, final_response, is_success=True, db_path=db_path)
    return 200, final_response
