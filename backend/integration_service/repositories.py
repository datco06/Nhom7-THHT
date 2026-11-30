"""
repositories.py – Tầng truy xuất dữ liệu (Repository Layer) cho Integration Service.

Trách nhiệm:
    - Quản lý bảng integration_logs, workflow_states và idempotency_records trong integration.db.
    - Sử dụng SQL tham số hóa và cơ chế transaction an toàn.
"""

import sqlite3
from typing import Any, Optional


class IntegrationLogRepository:
    """Repository thao tác trên bảng integration_logs."""

    @staticmethod
    def insert_log(conn: sqlite3.Connection, data: dict[str, Any]) -> None:
        conn.execute(
            """
            INSERT INTO integration_logs (
                log_id, correlation_id, order_id, invoice_id,
                source_service, target_service, operation, http_method, endpoint,
                request_payload, response_payload, http_status, duration_ms,
                status, error_message, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                data["log_id"],
                data["correlation_id"],
                data.get("order_id"),
                data.get("invoice_id"),
                data["source_service"],
                data["target_service"],
                data["operation"],
                data["http_method"],
                data["endpoint"],
                data.get("request_payload"),
                data.get("response_payload"),
                data.get("http_status"),
                data.get("duration_ms"),
                data["status"],
                data.get("error_message"),
                data["created_at"],
            ),
        )

    @staticmethod
    def list_logs(
        conn: sqlite3.Connection,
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
    ) -> tuple[list[dict[str, Any]], int]:
        conditions: list[str] = []
        params: list[Any] = []

        if correlation_id:
            conditions.append("correlation_id = ?")
            params.append(correlation_id.strip())
        if order_id:
            conditions.append("order_id = ?")
            params.append(order_id.strip())
        if invoice_id:
            conditions.append("invoice_id = ?")
            params.append(invoice_id.strip())
        if source_service:
            conditions.append("source_service = ?")
            params.append(source_service.strip())
        if target_service:
            conditions.append("target_service = ?")
            params.append(target_service.strip())
        if status:
            conditions.append("status = ?")
            params.append(status.strip())
        if from_date:
            conditions.append("created_at >= ?")
            params.append(from_date.strip())
        if to_date:
            conditions.append("created_at <= ?")
            params.append(to_date.strip())

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        total_items = conn.execute(
            f"SELECT COUNT(*) FROM integration_logs {where_clause};",
            params,
        ).fetchone()[0]

        offset = (page - 1) * page_size
        rows = conn.execute(
            f"""
            SELECT log_id, correlation_id, order_id, invoice_id,
                   source_service, target_service, operation, http_method, endpoint,
                   request_payload, response_payload, http_status, duration_ms,
                   status, error_message, created_at
            FROM integration_logs
            {where_clause}
            ORDER BY created_at DESC, log_id DESC
            LIMIT ? OFFSET ?;
            """,
            [*params, page_size, offset],
        ).fetchall()
        return [dict(r) for r in rows], total_items

    @staticmethod
    def get_by_id(conn: sqlite3.Connection, log_id: str) -> Optional[dict[str, Any]]:
        row = conn.execute(
            """
            SELECT log_id, correlation_id, order_id, invoice_id,
                   source_service, target_service, operation, http_method, endpoint,
                   request_payload, response_payload, http_status, duration_ms,
                   status, error_message, created_at
            FROM integration_logs
            WHERE log_id = ?;
            """,
            (log_id,),
        ).fetchone()
        return dict(row) if row else None


class WorkflowStateRepository:
    """Repository thao tác trên bảng workflow_states."""

    @staticmethod
    def create_workflow(conn: sqlite3.Connection, data: dict[str, Any]) -> dict[str, Any]:
        conn.execute(
            """
            INSERT INTO workflow_states (
                workflow_id, correlation_id, order_id, invoice_id,
                workflow_type, current_step, status, retry_count, last_error,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                data["workflow_id"],
                data["correlation_id"],
                data["order_id"],
                data.get("invoice_id"),
                data["workflow_type"],
                data["current_step"],
                data["status"],
                data.get("retry_count", 0),
                data.get("last_error"),
                data["created_at"],
                data["updated_at"],
            ),
        )
        return WorkflowStateRepository.get_by_id(conn, data["workflow_id"])  # type: ignore[return-value]

    @staticmethod
    def update_workflow(
        conn: sqlite3.Connection,
        workflow_id: str,
        current_step: Optional[str] = None,
        status: Optional[str] = None,
        invoice_id: Optional[str] = None,
        last_error: Optional[str] = None,
        increment_retry: bool = False,
        updated_at: str = "",
    ) -> Optional[dict[str, Any]]:
        set_clauses: list[str] = ["updated_at = ?"]
        params: list[Any] = [updated_at]

        if current_step is not None:
            set_clauses.append("current_step = ?")
            params.append(current_step)
        if status is not None:
            set_clauses.append("status = ?")
            params.append(status)
        if invoice_id is not None:
            set_clauses.append("invoice_id = ?")
            params.append(invoice_id)
        if last_error is not None:
            set_clauses.append("last_error = ?")
            params.append(last_error)
        if increment_retry:
            set_clauses.append("retry_count = retry_count + 1")

        params.append(workflow_id)
        conn.execute(
            f"UPDATE workflow_states SET {', '.join(set_clauses)} WHERE workflow_id = ?;",
            params,
        )
        return WorkflowStateRepository.get_by_id(conn, workflow_id)

    @staticmethod
    def get_by_id(conn: sqlite3.Connection, workflow_id: str) -> Optional[dict[str, Any]]:
        row = conn.execute(
            """
            SELECT workflow_id, correlation_id, order_id, invoice_id,
                   workflow_type, current_step, status, retry_count, last_error,
                   created_at, updated_at
            FROM workflow_states
            WHERE workflow_id = ?;
            """,
            (workflow_id,),
        ).fetchone()
        return dict(row) if row else None

    @staticmethod
    def list_workflows(
        conn: sqlite3.Connection,
        page: int = 1,
        page_size: int = 20,
        status: Optional[str] = None,
        workflow_type: Optional[str] = None,
        order_id: Optional[str] = None,
    ) -> tuple[list[dict[str, Any]], int]:
        conditions: list[str] = []
        params: list[Any] = []
        if status:
            conditions.append("status = ?")
            params.append(status.strip())
        if workflow_type:
            conditions.append("workflow_type = ?")
            params.append(workflow_type.strip())
        if order_id:
            conditions.append("order_id = ?")
            params.append(order_id.strip())

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        total_items = conn.execute(
            f"SELECT COUNT(*) FROM workflow_states {where_clause};",
            params,
        ).fetchone()[0]

        offset = (page - 1) * page_size
        rows = conn.execute(
            f"""
            SELECT workflow_id, correlation_id, order_id, invoice_id,
                   workflow_type, current_step, status, retry_count, last_error,
                   created_at, updated_at
            FROM workflow_states
            {where_clause}
            ORDER BY created_at DESC, workflow_id DESC
            LIMIT ? OFFSET ?;
            """,
            [*params, page_size, offset],
        ).fetchall()
        return [dict(r) for r in rows], total_items

    @staticmethod
    def list_incomplete_workflows(conn: sqlite3.Connection) -> list[dict[str, Any]]:
        """Lấy các workflow đang dở dang (RUNNING hoặc COMPENSATING) để khôi phục."""
        rows = conn.execute(
            """
            SELECT workflow_id, correlation_id, order_id, invoice_id,
                   workflow_type, current_step, status, retry_count, last_error,
                   created_at, updated_at
            FROM workflow_states
            WHERE status IN ('PENDING', 'RUNNING', 'COMPENSATING')
            ORDER BY created_at ASC;
            """
        ).fetchall()
        return [dict(r) for r in rows]


class IdempotencyRepository:
    """Repository thao tác trên bảng idempotency_records."""

    @staticmethod
    def get_record(
        conn: sqlite3.Connection,
        idempotency_key: str,
        endpoint: str,
    ) -> Optional[dict[str, Any]]:
        row = conn.execute(
            """
            SELECT idempotency_key, endpoint, request_hash, workflow_id,
                   status, response_status, response_body, created_at, updated_at
            FROM idempotency_records
            WHERE idempotency_key = ? AND endpoint = ?;
            """,
            (idempotency_key, endpoint),
        ).fetchone()
        return dict(row) if row else None

    @staticmethod
    def insert_in_progress(
        conn: sqlite3.Connection,
        idempotency_key: str,
        endpoint: str,
        request_hash: str,
        workflow_id: Optional[str],
        now: str,
    ) -> None:
        conn.execute(
            """
            INSERT INTO idempotency_records (
                idempotency_key, endpoint, request_hash, workflow_id,
                status, response_status, response_body, created_at, updated_at
            ) VALUES (?, ?, ?, ?, 'IN_PROGRESS', NULL, NULL, ?, ?);
            """,
            (idempotency_key, endpoint, request_hash, workflow_id, now, now),
        )

    @staticmethod
    def mark_completed(
        conn: sqlite3.Connection,
        idempotency_key: str,
        endpoint: str,
        response_status: int,
        response_body: str,
        updated_at: str,
    ) -> None:
        conn.execute(
            """
            UPDATE idempotency_records
            SET status = 'COMPLETED',
                response_status = ?,
                response_body = ?,
                updated_at = ?
            WHERE idempotency_key = ? AND endpoint = ?;
            """,
            (response_status, response_body, updated_at, idempotency_key, endpoint),
        )

    @staticmethod
    def mark_failed(
        conn: sqlite3.Connection,
        idempotency_key: str,
        endpoint: str,
        response_status: int,
        response_body: str,
        updated_at: str,
    ) -> None:
        conn.execute(
            """
            UPDATE idempotency_records
            SET status = 'FAILED',
                response_status = ?,
                response_body = ?,
                updated_at = ?
            WHERE idempotency_key = ? AND endpoint = ?;
            """,
            (response_status, response_body, updated_at, idempotency_key, endpoint),
        )
