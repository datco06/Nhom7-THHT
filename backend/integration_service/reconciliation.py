"""
reconciliation.py – Cơ chế đối soát dữ liệu liên phân hệ (Data Reconciliation).

Nguyên tắc:
    - Chỉ sử dụng Internal REST API thông qua call_service().
    - Không truy cập trực tiếp SQLite database của Sales, Inventory, Invoice, Payment.
    - Chỉ đọc dữ liệu, không tự ý sửa đổi dữ liệu nghiệp vụ.
    - Phân loại kết quả: CONSISTENT, IN_PROGRESS, PENDING_SYNC, INCONSISTENT, UNKNOWN.
"""

from pathlib import Path
from typing import Any, Optional
import uuid

from backend.common.database_utils import get_db_connection
from backend.common.exceptions import MiniERPBaseException, ResourceNotFoundException
from backend.integration_service.api_client import call_service
from backend.integration_service.config import settings


RECON_CONSISTENT = "CONSISTENT"
RECON_IN_PROGRESS = "IN_PROGRESS"
RECON_PENDING_SYNC = "PENDING_SYNC"
RECON_INCONSISTENT = "INCONSISTENT"
RECON_UNKNOWN = "UNKNOWN"


def _has_active_workflow(order_id: Optional[str] = None, invoice_id: Optional[str] = None, db_path: Optional[Path | str] = None) -> bool:
    """Kiểm tra xem có workflow RUNNING/COMPENSATING nào đang xử lý cho order/invoice này không."""
    target_db = Path(db_path) if db_path else settings.database_path
    if not target_db.exists():
        return False
    with get_db_connection(target_db) as conn:
        if order_id:
            row = conn.execute(
                "SELECT 1 FROM workflow_states WHERE order_id = ? AND status IN ('RUNNING', 'COMPENSATING') LIMIT 1",
                (order_id,),
            ).fetchone()
            if row:
                return True
        if invoice_id:
            row = conn.execute(
                "SELECT 1 FROM workflow_states WHERE invoice_id = ? AND status IN ('RUNNING', 'COMPENSATING') LIMIT 1",
                (invoice_id,),
            ).fetchone()
            if row:
                return True
    return False


async def reconcile_order(
    order_id: str,
    correlation_id: Optional[str] = None,
    db_path: Optional[Path | str] = None,
) -> dict[str, Any]:
    """
    Đối soát dữ liệu một đơn hàng qua Sales, Inventory, Invoice và Payment Internal APIs.
    """
    corr_id = correlation_id or f"RECON-{uuid.uuid4().hex[:8].upper()}"
    issues: list[str] = []
    unavailable_services: list[str] = []

    # 1. Lấy thông tin đơn hàng từ Sales Service
    try:
        order_res = await call_service(
            target_service="sales_service",
            method="GET",
            endpoint=f"/internal/orders/{order_id}",
            operation="reconcile_get_order",
            correlation_id=corr_id,
            order_id=order_id,
            log_enabled=False,
        )
        order = order_res["data"]
    except ResourceNotFoundException:
        return {
            "order_id": order_id,
            "status": RECON_INCONSISTENT,
            "issues": [f"Không tìm thấy đơn hàng '{order_id}' tại Sales Service."],
            "unavailable_services": [],
        }
    except MiniERPBaseException as exc:
        return {
            "order_id": order_id,
            "status": RECON_UNKNOWN,
            "issues": [f"Không thể truy vấn Sales Service: {exc.message}"],
            "unavailable_services": ["sales_service"],
        }

    order_status = order.get("status")
    active_wf = _has_active_workflow(order_id=order_id, db_path=db_path)

    # 2. Lấy hóa đơn theo order_id từ Invoice Service
    invoices: list[dict[str, Any]] = []
    try:
        inv_res = await call_service(
            target_service="invoice_service",
            method="GET",
            endpoint="/internal/invoices",
            operation="reconcile_list_invoices",
            correlation_id=corr_id,
            order_id=order_id,
            params={"order_id": order_id, "page_size": 20},
            log_enabled=False,
        )
        inv_data = inv_res.get("data", {})
        invoices = inv_data.get("items", inv_data) if isinstance(inv_data, dict) else inv_data
        if not isinstance(invoices, list):
            invoices = []
    except MiniERPBaseException:
        unavailable_services.append("invoice_service")

    # 3. Kiểm tra quy tắc Sales <-> Invoice
    if "invoice_service" not in unavailable_services:
        if order_status in ("CONFIRMED", "COMPLETED"):
            if len(invoices) == 0:
                issues.append(f"Đơn hàng '{order_id}' ở trạng thái {order_status} nhưng chưa có hóa đơn.")
            elif len(invoices) > 1:
                issues.append(f"Đơn hàng '{order_id}' có {len(invoices)} hóa đơn (kỳ vọng tối đa 1).")
            else:
                inv = invoices[0]
                if inv.get("customer_id") != order.get("customer_id"):
                    issues.append("Mã khách hàng trên hóa đơn không khớp với đơn hàng.")
                if inv.get("total_amount") != order.get("total_amount"):
                    issues.append(
                        f"Tổng tiền hóa đơn ({inv.get('total_amount')}) không khớp đơn hàng ({order.get('total_amount')})."
                    )

    # 4. Kiểm tra quy tắc Sales <-> Inventory (lịch sử xuất/nhập kho theo order_id)
    try:
        mov_res = await call_service(
            target_service="inventory_service",
            method="GET",
            endpoint="/internal/inventory/logs",
            operation="reconcile_inventory_logs",
            correlation_id=corr_id,
            order_id=order_id,
            params={"reference_id": order_id, "page_size": 100},
            log_enabled=False,
        )
        mov_data = mov_res.get("data", {})
        movements = mov_data.get("items", mov_data) if isinstance(mov_data, dict) else mov_data
        if not isinstance(movements, list):
            movements = []

        exported_qty = sum(m.get("quantity", 0) for m in movements if m.get("movement_type") == "EXPORT")
        restored_qty = sum(m.get("quantity", 0) for m in movements if m.get("movement_type") == "RESTORE")
        if restored_qty > exported_qty:
            issues.append(f"Số lượng hoàn kho ({restored_qty}) vượt quá số lượng đã xuất ({exported_qty}).")
        if order_status in ("CONFIRMED", "COMPLETED") and exported_qty <= 0:
            issues.append(f"Đơn hàng '{order_id}' ở trạng thái {order_status} nhưng chưa có lịch sử xuất kho.")
    except MiniERPBaseException:
        unavailable_services.append("inventory_service")

    # 5. Kiểm tra quy tắc Invoice <-> Payment <-> Sales
    if invoices and "invoice_service" not in unavailable_services:
        inv = invoices[0]
        inv_id = inv.get("invoice_id")
        payment_status = inv.get("payment_status")
        try:
            pay_res = await call_service(
                target_service="payment_service",
                method="GET",
                endpoint="/internal/payments",
                operation="reconcile_list_payments",
                correlation_id=corr_id,
                order_id=order_id,
                invoice_id=inv_id,
                params={"invoice_id": inv_id, "page_size": 20},
                log_enabled=False,
            )
            pay_data = pay_res.get("data", {})
            payments = pay_data.get("items", pay_data) if isinstance(pay_data, dict) else pay_data
            if not isinstance(payments, list):
                payments = []
            success_payments = [p for p in payments if p.get("payment_status") == "SUCCESS"]

            if payment_status == "PAID" and len(success_payments) == 0:
                issues.append(f"Hóa đơn '{inv_id}' đã PAID nhưng không có giao dịch thanh toán SUCCESS.")
            if len(success_payments) > 1:
                issues.append(f"Hóa đơn '{inv_id}' có {len(success_payments)} giao dịch SUCCESS.")
            if len(success_payments) == 1:
                if success_payments[0].get("amount") != inv.get("total_amount"):
                    issues.append("Số tiền thanh toán SUCCESS không khớp tổng tiền hóa đơn.")
                if payment_status == "UNPAID":
                    if active_wf:
                        return {
                            "order_id": order_id,
                            "status": RECON_PENDING_SYNC,
                            "issues": ["Payment đã SUCCESS nhưng hóa đơn chưa đồng bộ PAID (đang có workflow xử lý)."],
                            "unavailable_services": unavailable_services,
                        }
                    issues.append("Payment đã SUCCESS nhưng hóa đơn vẫn UNPAID.")
            if order_status == "COMPLETED" and payment_status != "PAID":
                issues.append(f"Đơn hàng '{order_id}' đã COMPLETED nhưng hóa đơn chưa PAID.")
        except MiniERPBaseException:
            unavailable_services.append("payment_service")

    if unavailable_services and not issues:
        status = RECON_UNKNOWN
    elif issues:
        status = RECON_IN_PROGRESS if active_wf else RECON_INCONSISTENT
    else:
        status = RECON_IN_PROGRESS if active_wf else RECON_CONSISTENT

    return {
        "order_id": order_id,
        "order_status": order_status,
        "status": status,
        "issues": issues,
        "unavailable_services": unavailable_services,
    }


async def reconcile_system(
    correlation_id: Optional[str] = None,
    limit: int = 20,
    db_path: Optional[Path | str] = None,
) -> dict[str, Any]:
    """Đối soát tập đơn hàng gần nhất trong phạm vi giới hạn."""
    corr_id = correlation_id or f"RECON-SYS-{uuid.uuid4().hex[:8].upper()}"
    try:
        orders_res = await call_service(
            target_service="sales_service",
            method="GET",
            endpoint="/internal/orders",
            operation="reconcile_list_orders",
            correlation_id=corr_id,
            params={"page": 1, "page_size": limit},
            log_enabled=False,
        )
        orders_data = orders_res.get("data", {})
        orders = orders_data.get("items", []) if isinstance(orders_data, dict) else []
    except MiniERPBaseException as exc:
        return {
            "status": RECON_UNKNOWN,
            "checked_count": 0,
            "summary": {},
            "results": [],
            "error": f"Không thể lấy danh sách đơn hàng từ Sales Service: {exc.message}",
        }

    results = []
    summary = {
        RECON_CONSISTENT: 0,
        RECON_IN_PROGRESS: 0,
        RECON_PENDING_SYNC: 0,
        RECON_INCONSISTENT: 0,
        RECON_UNKNOWN: 0,
    }
    for o in orders:
        oid = o.get("order_id")
        if oid:
            res = await reconcile_order(oid, correlation_id=corr_id, db_path=db_path)
            results.append(res)
            summary[res["status"]] = summary.get(res["status"], 0) + 1

    overall = RECON_CONSISTENT
    if summary[RECON_INCONSISTENT] > 0:
        overall = RECON_INCONSISTENT
    elif summary[RECON_UNKNOWN] > 0:
        overall = RECON_UNKNOWN
    elif summary[RECON_PENDING_SYNC] > 0:
        overall = RECON_PENDING_SYNC
    elif summary[RECON_IN_PROGRESS] > 0:
        overall = RECON_IN_PROGRESS

    return {
        "status": overall,
        "checked_count": len(results),
        "summary": summary,
        "results": results,
    }
