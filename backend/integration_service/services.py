"""
services.py – Tầng xử lý dữ liệu tổng hợp, Proxy Public API và Idempotency cho Integration Service.

Trách nhiệm:
    - Quản lý bảng idempotency_records bền vững trong integration.db.
    - Tổng hợp dữ liệu Dashboard từ 4 phân hệ (không trả 0 giả khi dịch vụ lỗi).
    - Kiểm tra trạng thái 5 dịch vụ (/ready).
    - Chuyển tiếp (Proxy) các Public API CRUD/Tra cứu tới đúng phân hệ sở hữu.
    - Tra cứu Integration Logs và Workflow States.
"""

import asyncio
import hashlib
import json
import time
from pathlib import Path
from typing import Any, Optional
import httpx

from backend.common.constants import ErrorCode
from backend.common.database_utils import get_db_connection, immediate_transaction
from backend.common.exceptions import (
    IdempotencyConflictException,
    ResourceNotFoundException,
    WorkflowInProgressException,
)
from backend.common.utils import utc_now_iso

from .api_client import call_service, client_manager
from .config import settings
from .database import is_ready as is_integration_db_ready
from .repositories import (
    IdempotencyRepository,
    IntegrationLogRepository,
    WorkflowStateRepository,
)


def _resolve_db_path(db_path: Optional[Path | str]) -> Path:
    return Path(db_path) if db_path else settings.database_path


def compute_request_hash(payload: dict[str, Any]) -> str:
    """Tính SHA-256 fingerprint của request payload đã chuẩn hóa."""
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def reserve_idempotency(
    idempotency_key: Optional[str],
    endpoint: str,
    payload: dict[str, Any],
    workflow_id: Optional[str] = None,
    db_path: Optional[Path | str] = None,
) -> Optional[tuple[int, dict[str, Any]]]:
    """
    Kiểm tra hoặc giữ chỗ Idempotency-Key trong integration.db bằng BEGIN IMMEDIATE.
    Returns:
        - None nếu đây là request mới và đã giữ chỗ IN_PROGRESS thành công.
        - (status_code, response_dict) nếu đã COMPLETED/FAILED trước đó với cùng nội dung.
    Raises:
        - IdempotencyConflictException (409) nếu cùng key nhưng khác nội dung.
        - WorkflowInProgressException (409) nếu request trước đó đang chạy.
    """
    if not idempotency_key or not idempotency_key.strip():
        return None

    key = idempotency_key.strip()
    req_hash = compute_request_hash(payload)
    target_db = _resolve_db_path(db_path)
    now = utc_now_iso()

    with get_db_connection(target_db) as conn:
        with immediate_transaction(conn):
            existing = IdempotencyRepository.get_record(conn, key, endpoint)
            if existing is not None:
                if existing["request_hash"] != req_hash:
                    raise IdempotencyConflictException(
                        detail=f"Idempotency-Key '{key}' đã được sử dụng cho nội dung khác.",
                        details={"idempotency_key": key, "endpoint": endpoint},
                    )
                if existing["status"] == "IN_PROGRESS":
                    raise WorkflowInProgressException(key)
                if existing["response_body"]:
                    return (
                        existing["response_status"] or 200,
                        json.loads(existing["response_body"]),
                    )
                return None

            IdempotencyRepository.insert_in_progress(
                conn=conn,
                idempotency_key=key,
                endpoint=endpoint,
                request_hash=req_hash,
                workflow_id=workflow_id,
                now=now,
            )
            return None


def complete_idempotency(
    idempotency_key: Optional[str],
    endpoint: str,
    status_code: int,
    response_body: dict[str, Any],
    is_success: bool = True,
    db_path: Optional[Path | str] = None,
) -> None:
    """Lưu kết quả cuối cùng của Idempotency-Key vào integration.db."""
    if not idempotency_key or not idempotency_key.strip():
        return

    key = idempotency_key.strip()
    target_db = _resolve_db_path(db_path)
    now = utc_now_iso()
    body_json = json.dumps(response_body, ensure_ascii=False)

    with get_db_connection(target_db) as conn:
        with immediate_transaction(conn):
            if is_success:
                IdempotencyRepository.mark_completed(conn, key, endpoint, status_code, body_json, now)
            else:
                IdempotencyRepository.mark_failed(conn, key, endpoint, status_code, body_json, now)


# =============================================================================
# DASHBOARD & SYSTEM STATUS
# =============================================================================

async def get_dashboard_summary(correlation_id: str) -> dict[str, Any]:
    """
    Tổng hợp 8 chỉ số KPI từ 4 phân hệ độc lập.
    Không trả 0 giả nếu bất kỳ phân hệ nào không khả dụng.
    """
    sales_task = call_service("sales_service", "GET", "/internal/orders/summary", "dashboard_sales", correlation_id, log_enabled=False)
    inv_task = call_service("inventory_service", "GET", "/internal/stock/summary", "dashboard_inventory", correlation_id, log_enabled=False)
    invoice_task = call_service("invoice_service", "GET", "/internal/invoices/summary", "dashboard_invoice", correlation_id, log_enabled=False)
    pay_task = call_service("payment_service", "GET", "/internal/payments/summary", "dashboard_payment", correlation_id, log_enabled=False)

    sales_res, inv_res, invoice_res, pay_res = await asyncio.gather(
        sales_task, inv_task, invoice_task, pay_task
    )

    sales_data = sales_res["data"]
    inv_data = inv_res["data"]
    invoice_data = invoice_res["data"]
    pay_data = pay_res["data"]

    completed_orders = sales_data.get("orders_by_status", {}).get("COMPLETED", 0)

    return {
        "total_orders": sales_data.get("total_orders", 0),
        "completed_orders": completed_orders,
        "unpaid_invoices": invoice_data.get("unpaid_invoices", 0),
        "paid_invoices": invoice_data.get("paid_invoices", 0),
        "total_revenue": pay_data.get("total_success_amount", 0),
        "total_products": inv_data.get("total_products", 0),
        "total_stock_quantity": inv_data.get("total_stock_quantity", 0),
        "low_stock_products": inv_data.get("low_stock_products", 0),
    }


async def get_recent_orders(correlation_id: str, limit: int = 5) -> list[dict[str, Any]]:
    """Lấy danh sách các đơn hàng gần nhất từ Sales Service."""
    res = await call_service(
        "sales_service",
        "GET",
        "/internal/orders/summary",
        "dashboard_recent_orders",
        correlation_id,
        params={"recent_limit": limit},
        log_enabled=False,
    )
    return res["data"].get("recent_orders", [])


async def _probe_service(name: str, port: int, base_url: str) -> dict[str, Any]:
    client = client_manager.get_client()
    url = f"{base_url.rstrip('/')}/ready"
    start = time.perf_counter()
    try:
        resp = await client.get(url, timeout=3.0)
        ms = int((time.perf_counter() - start) * 1000)
        if resp.status_code == 200:
            body = resp.json()
            return {
                "service": name,
                "port": port,
                "status": "running",
                "database": body.get("database", "connected"),
                "response_time_ms": ms,
            }
        return {
            "service": name,
            "port": port,
            "status": "degraded",
            "database": "disconnected",
            "response_time_ms": ms,
        }
    except httpx.TimeoutException:
        return {"service": name, "port": port, "status": "timeout", "database": "unknown", "response_time_ms": None}
    except Exception:
        return {"service": name, "port": port, "status": "down", "database": "unknown", "response_time_ms": None}


async def get_services_status() -> dict[str, Any]:
    """Kiểm tra trạng thái hoạt động và database của cả 5 dịch vụ."""
    int_status = {
        "service": "Integration Service",
        "port": settings.integration_port,
        "status": "running",
        "database": "connected" if is_integration_db_ready() else "disconnected",
        "response_time_ms": 0,
    }
    probes = await asyncio.gather(
        _probe_service("Sales Service", 8001, settings.sales_service_url),
        _probe_service("Inventory Service", 8002, settings.inventory_service_url),
        _probe_service("Invoice Service", 8003, settings.invoice_service_url),
        _probe_service("Payment Service", 8004, settings.payment_service_url),
    )
    return {"services": [int_status, *probes]}


# =============================================================================
# INTEGRATION LOGS & WORKFLOW STATES QUERIES
# =============================================================================

def list_integration_logs(
    page: int = 1,
    page_size: int = 20,
    correlation_id: Optional[str] = None,
    order_id: Optional[str] = None,
    invoice_id: Optional[str] = None,
    source_service: Optional[str] = None,
    target_service: Optional[str] = None,
    status: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    db_path: Optional[Path | str] = None,
) -> tuple[list[dict[str, Any]], int]:
    with get_db_connection(_resolve_db_path(db_path)) as conn:
        return IntegrationLogRepository.list_logs(
            conn=conn,
            page=page,
            page_size=page_size,
            correlation_id=correlation_id,
            order_id=order_id,
            invoice_id=invoice_id,
            source_service=source_service,
            target_service=target_service,
            status=status,
            from_date=from_date,
            to_date=to_date,
        )


def get_integration_log(log_id: str, db_path: Optional[Path | str] = None) -> dict[str, Any]:
    with get_db_connection(_resolve_db_path(db_path)) as conn:
        log = IntegrationLogRepository.get_by_id(conn, log_id)
        if not log:
            raise ResourceNotFoundException("IntegrationLog", log_id, error_code=ErrorCode.VALIDATION_ERROR.value)
        return log


def list_workflows(
    page: int = 1,
    page_size: int = 20,
    status: Optional[str] = None,
    workflow_type: Optional[str] = None,
    order_id: Optional[str] = None,
    db_path: Optional[Path | str] = None,
) -> tuple[list[dict[str, Any]], int]:
    with get_db_connection(_resolve_db_path(db_path)) as conn:
        return WorkflowStateRepository.list_workflows(
            conn=conn,
            page=page,
            page_size=page_size,
            status=status,
            workflow_type=workflow_type,
            order_id=order_id,
        )


def get_workflow(workflow_id: str, db_path: Optional[Path | str] = None) -> dict[str, Any]:
    with get_db_connection(_resolve_db_path(db_path)) as conn:
        wf = WorkflowStateRepository.get_by_id(conn, workflow_id)
        if not wf:
            raise ResourceNotFoundException("WorkflowState", workflow_id, error_code=ErrorCode.VALIDATION_ERROR.value)
        return wf


def get_integration_statistics(db_path: Optional[Path | str] = None) -> dict[str, Any]:
    """Tính toán thống kê HTTP calls và Workflow từ dữ liệu thực tế trong integration.db."""
    with get_db_connection(_resolve_db_path(db_path)) as conn:
        log_row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_calls,
                SUM(CASE WHEN status = 'SUCCESS' THEN 1 ELSE 0 END) AS success_calls,
                SUM(CASE WHEN status = 'FAILED' THEN 1 ELSE 0 END) AS failed_calls,
                SUM(CASE WHEN status = 'TIMEOUT' THEN 1 ELSE 0 END) AS timeout_calls,
                AVG(duration_ms) AS avg_duration_ms
            FROM integration_logs
            """
        ).fetchone()

        total_calls = log_row["total_calls"] or 0
        success_calls = log_row["success_calls"] or 0
        failed_calls = log_row["failed_calls"] or 0
        timeout_calls = log_row["timeout_calls"] or 0
        success_rate = round((success_calls / total_calls) * 100, 2) if total_calls > 0 else 0.0
        avg_duration = round(float(log_row["avg_duration_ms"]), 2) if log_row["avg_duration_ms"] is not None else 0.0

        by_service_rows = conn.execute(
            """
            SELECT
                target_service,
                COUNT(*) AS total,
                SUM(CASE WHEN status IN ('FAILED', 'TIMEOUT') THEN 1 ELSE 0 END) AS errors
            FROM integration_logs
            GROUP BY target_service
            """
        ).fetchall()
        by_service = {
            r["target_service"]: {"total": r["total"], "errors": r["errors"] or 0}
            for r in by_service_rows
        }

        wf_rows = conn.execute(
            "SELECT status, COUNT(*) AS cnt FROM workflow_states GROUP BY status"
        ).fetchall()
        wf_counts = {r["status"]: r["cnt"] for r in wf_rows}

    return {
        "http_calls": {
            "total": total_calls,
            "success": success_calls,
            "failed": failed_calls,
            "timeout": timeout_calls,
            "success_rate_percent": success_rate,
            "avg_duration_ms": avg_duration,
            "by_service": by_service,
        },
        "workflows": {
            "completed": wf_counts.get("COMPLETED", 0),
            "running": wf_counts.get("RUNNING", 0),
            "failed": wf_counts.get("FAILED", 0),
            "compensating": wf_counts.get("COMPENSATING", 0),
            "compensated": wf_counts.get("COMPENSATED", 0),
            "needs_recovery": wf_counts.get("RUNNING", 0) + wf_counts.get("COMPENSATING", 0),
        },
    }
