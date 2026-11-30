"""
recovery.py – Khôi phục và đối soát các workflow bị gián đoạn sau sự cố/timeout.

Trách nhiệm:
    - Đọc danh sách workflow đang dở dang (RUNNING, COMPENSATING) từ integration.db.
    - Đối soát trạng thái thực tế từ các dịch vụ có thẩm quyền (Sales, Inventory, Invoice, Payment).
    - Tiếp tục hoàn tất các bước còn thiếu mà không tạo trùng đơn hàng, hóa đơn hoặc thanh toán.
"""

from pathlib import Path
from typing import Any, Optional

from backend.common.constants import OrderStatus, WorkflowStatus
from backend.common.database_utils import get_db_connection, transaction
from backend.common.exceptions import MiniERPBaseException
from backend.common.utils import utc_now_iso

from ..api_client import call_service
from ..config import settings
from ..repositories import WorkflowStateRepository


def _mark_wf(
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
                increment_retry=True,
                updated_at=utc_now_iso(),
            )


async def recover_workflow_by_id(
    workflow_id: str,
    db_path: Optional[Path | str] = None,
) -> dict[str, Any]:
    """Khôi phục một workflow cụ thể theo workflow_id."""
    target_db = Path(db_path) if db_path else settings.database_path
    with get_db_connection(target_db) as conn:
        wf = WorkflowStateRepository.get_by_id(conn, workflow_id)

    if not wf:
        return {"workflow_id": workflow_id, "recovered": False, "reason": "Không tìm thấy workflow"}

    if wf["status"] in (WorkflowStatus.COMPLETED.value, WorkflowStatus.COMPENSATED.value):
        return {"workflow_id": workflow_id, "recovered": True, "status": wf["status"], "note": "Đã hoàn tất trước đó"}

    corr_id = wf["correlation_id"]
    order_id = wf["order_id"]
    invoice_id = wf.get("invoice_id")
    wf_type = wf["workflow_type"]

    if wf_type == "PLACE_ORDER_WORKFLOW":
        # Đối soát hóa đơn theo order_id
        try:
            inv_res = await call_service(
                "invoice_service",
                "GET",
                f"/internal/invoices/order/{order_id}",
                "recovery_check_invoice",
                corr_id,
                order_id=order_id,
            )
            invoice_id = inv_res["data"]["invoice_id"]
        except MiniERPBaseException:
            invoice_id = None

        if invoice_id:
            # Hóa đơn đã tồn tại -> đảm bảo đơn hàng được chuyển sang CONFIRMED
            ord_res = await call_service(
                "sales_service",
                "GET",
                f"/internal/orders/{order_id}",
                "recovery_check_order",
                corr_id,
                order_id=order_id,
            )
            if ord_res["data"]["status"] in ("PENDING", "PROCESSING"):
                if ord_res["data"]["status"] == "PENDING":
                    await call_service(
                        "sales_service",
                        "PATCH",
                        f"/internal/orders/{order_id}/status",
                        "recovery_mark_processing",
                        corr_id,
                        order_id=order_id,
                        json_body={"status": OrderStatus.PROCESSING.value},
                    )
                await call_service(
                    "sales_service",
                    "PATCH",
                    f"/internal/orders/{order_id}/status",
                    "recovery_confirm_order",
                    corr_id,
                    order_id=order_id,
                    invoice_id=invoice_id,
                    json_body={"status": OrderStatus.CONFIRMED.value},
                )
            _mark_wf(workflow_id, "COMPLETED", WorkflowStatus.COMPLETED.value, invoice_id=invoice_id, db_path=db_path)
            return {"workflow_id": workflow_id, "recovered": True, "status": "COMPLETED"}

    elif wf_type == "CONFIRM_PAYMENT_WORKFLOW" and invoice_id:
        # Kiểm tra xem Payment Service đã có giao dịch SUCCESS cho hóa đơn chưa
        pay_res = await call_service(
            "payment_service",
            "GET",
            f"/internal/payments/invoice/{invoice_id}/success",
            "recovery_check_payment",
            corr_id,
            order_id=order_id,
            invoice_id=invoice_id,
        )
        pay_data = pay_res["data"]

        # Đảm bảo Invoice chuyển sang PAID
        await call_service(
            "invoice_service",
            "PATCH",
            f"/internal/invoices/{invoice_id}/payment-status",
            "recovery_sync_invoice_paid",
            corr_id,
            order_id=order_id,
            invoice_id=invoice_id,
            json_body={
                "payment_status": "PAID",
                "paid_at": pay_data["confirmed_at"],
                "amount": pay_data["amount"],
            },
        )

        # Đảm bảo Sales Order chuyển sang COMPLETED
        ord_res = await call_service(
            "sales_service",
            "GET",
            f"/internal/orders/{order_id}",
            "recovery_check_order_for_complete",
            corr_id,
            order_id=order_id,
        )
        if ord_res["data"]["status"] == "CONFIRMED":
            await call_service(
                "sales_service",
                "PATCH",
                f"/internal/orders/{order_id}/status",
                "recovery_complete_order",
                corr_id,
                order_id=order_id,
                invoice_id=invoice_id,
                json_body={"status": OrderStatus.COMPLETED.value},
            )

        _mark_wf(workflow_id, "COMPLETED", WorkflowStatus.COMPLETED.value, invoice_id=invoice_id, db_path=db_path)
        return {"workflow_id": workflow_id, "recovered": True, "status": "COMPLETED"}

    return {"workflow_id": workflow_id, "recovered": False, "status": wf["status"]}


async def recover_all_incomplete(db_path: Optional[Path | str] = None) -> list[dict[str, Any]]:
    """Quét và khôi phục toàn bộ các workflow đang dở dang."""
    target_db = Path(db_path) if db_path else settings.database_path
    with get_db_connection(target_db) as conn:
        incomplete = WorkflowStateRepository.list_incomplete_workflows(conn)

    results: list[dict[str, Any]] = []
    for wf in incomplete:
        try:
            res = await recover_workflow_by_id(wf["workflow_id"], db_path=db_path)
            results.append(res)
        except Exception as exc:
            results.append({"workflow_id": wf["workflow_id"], "recovered": False, "error": str(exc)})
    return results
