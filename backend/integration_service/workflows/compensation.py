"""
compensation.py – Thực thi giao dịch bù trừ (Saga Compensation) cho Integration Service.

Trách nhiệm:
    - Hoàn kho khi xuất kho thành công nhưng lập hóa đơn thất bại chắc chắn.
    - Cập nhật trạng thái đơn hàng sang FAILED.
    - Cập nhật workflow_states: COMPENSATING -> COMPENSATED (chỉ khi bù trừ thành công).
"""

from pathlib import Path
from typing import Any, Optional

from backend.common.constants import WorkflowStatus
from backend.common.database_utils import get_db_connection, transaction
from backend.common.utils import utc_now_iso

from ..api_client import call_service
from ..config import settings
from ..repositories import WorkflowStateRepository


def _update_wf(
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


async def compensate_order_creation(
    workflow_id: str,
    correlation_id: str,
    order_id: str,
    items: list[dict[str, Any]],
    reason: str,
    db_path: Optional[Path | str] = None,
) -> bool:
    """
    Thực hiện bồi hoàn Saga khi tạo hóa đơn thất bại sau khi đã xuất kho:
    1. Đánh dấu workflow COMPENSATING.
    2. Gọi Inventory Service POST /internal/stock/restore với mã ổn định RESTORE-{order_id}.
    3. Gọi Sales Service PATCH /internal/orders/{order_id}/status -> FAILED.
    4. Chỉ đánh dấu COMPENSATED khi các bước bồi hoàn thành công.
    """
    _update_wf(
        workflow_id=workflow_id,
        step="COMPENSATE_RESTORE_STOCK",
        status=WorkflowStatus.COMPENSATING.value,
        last_error=reason,
        db_path=db_path,
    )

    restore_op_id = f"RESTORE-{order_id}"
    restore_items = [{"product_id": i["product_id"], "quantity": i["quantity"]} for i in items]

    try:
        await call_service(
            target_service="inventory_service",
            method="POST",
            endpoint="/internal/stock/restore",
            operation="compensate_restore_stock",
            correlation_id=correlation_id,
            order_id=order_id,
            json_body={
                "operation_id": restore_op_id,
                "order_id": order_id,
                "items": restore_items,
                "reason": f"Bồi hoàn tự động do lỗi lập hóa đơn: {reason}",
            },
        )
    except Exception as exc:
        _update_wf(
            workflow_id=workflow_id,
            step="COMPENSATE_RESTORE_STOCK",
            status=WorkflowStatus.COMPENSATING.value,
            last_error=f"Hoàn kho thất bại: {exc}",
            db_path=db_path,
        )
        return False

    try:
        await call_service(
            target_service="sales_service",
            method="PATCH",
            endpoint=f"/internal/orders/{order_id}/status",
            operation="compensate_order_failed",
            correlation_id=correlation_id,
            order_id=order_id,
            json_body={"status": "FAILED", "note": f"Bồi hoàn: {reason}"},
        )
    except Exception as exc:
        _update_wf(
            workflow_id=workflow_id,
            step="COMPENSATE_ORDER_STATUS",
            status=WorkflowStatus.COMPENSATING.value,
            last_error=f"Cập nhật đơn hàng FAILED thất bại: {exc}",
            db_path=db_path,
        )
        return False

    _update_wf(
        workflow_id=workflow_id,
        step="COMPENSATED",
        status=WorkflowStatus.COMPENSATED.value,
        last_error=reason,
        db_path=db_path,
    )
    return True
