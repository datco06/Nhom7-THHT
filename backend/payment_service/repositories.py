"""
repositories.py – Tầng truy xuất dữ liệu (Repository Layer) cho Payment Service.

Trách nhiệm:
    - Thực hiện mọi câu lệnh SQL tham số hóa tới payment.db.
    - Hỗ trợ tra cứu theo payment_id, transaction_code, invoice_id (SUCCESS), danh sách phân trang.
    - Tính toán doanh thu thực thu mô phỏng từ các giao dịch SUCCESS.
    - Không chứa logic HTTP hoặc HTTPException.
"""

import sqlite3
from typing import Any, Optional


class PaymentRepository:
    """Repository thao tác trên bảng payments trong payment.db."""

    @staticmethod
    def list_payments(
        conn: sqlite3.Connection,
        page: int = 1,
        page_size: int = 20,
        payment_id: Optional[str] = None,
        transaction_code: Optional[str] = None,
        invoice_id: Optional[str] = None,
        order_id: Optional[str] = None,
        payment_method: Optional[str] = None,
        status: Optional[str] = None,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
    ) -> tuple[list[dict[str, Any]], int]:
        """Lấy danh sách giao dịch thanh toán có phân trang và lọc đa tiêu chí."""
        conditions: list[str] = []
        params: list[Any] = []

        if payment_id:
            conditions.append("payment_id LIKE ?")
            params.append(f"%{payment_id.strip()}%")
        if transaction_code:
            conditions.append("transaction_code LIKE ?")
            params.append(f"%{transaction_code.strip()}%")
        if invoice_id:
            conditions.append("invoice_id = ?")
            params.append(invoice_id.strip())
        if order_id:
            conditions.append("order_id = ?")
            params.append(order_id.strip())
        if payment_method:
            conditions.append("payment_method = ?")
            params.append(payment_method.strip())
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
            f"SELECT COUNT(*) FROM payments {where_clause};",
            params,
        ).fetchone()[0]

        offset = (page - 1) * page_size
        rows = conn.execute(
            f"""
            SELECT payment_id, transaction_code, invoice_id, order_id, amount,
                   payment_method, status, failure_reason, confirmed_at,
                   created_at, updated_at
            FROM payments
            {where_clause}
            ORDER BY created_at DESC, payment_id DESC
            LIMIT ? OFFSET ?;
            """,
            [*params, page_size, offset],
        ).fetchall()
        return [dict(row) for row in rows], total_items

    @staticmethod
    def get_by_id(conn: sqlite3.Connection, payment_id: str) -> Optional[dict[str, Any]]:
        """Tra cứu giao dịch theo payment_id."""
        row = conn.execute(
            """
            SELECT payment_id, transaction_code, invoice_id, order_id, amount,
                   payment_method, status, failure_reason, confirmed_at,
                   created_at, updated_at
            FROM payments
            WHERE payment_id = ?;
            """,
            (payment_id,),
        ).fetchone()
        return dict(row) if row else None

    @staticmethod
    def get_by_transaction_code(conn: sqlite3.Connection, transaction_code: str) -> Optional[dict[str, Any]]:
        """Tra cứu giao dịch theo transaction_code."""
        row = conn.execute(
            """
            SELECT payment_id, transaction_code, invoice_id, order_id, amount,
                   payment_method, status, failure_reason, confirmed_at,
                   created_at, updated_at
            FROM payments
            WHERE transaction_code = ?;
            """,
            (transaction_code,),
        ).fetchone()
        return dict(row) if row else None

    @staticmethod
    def get_success_by_invoice_id(conn: sqlite3.Connection, invoice_id: str) -> Optional[dict[str, Any]]:
        """Tra cứu giao dịch SUCCESS của một hóa đơn."""
        row = conn.execute(
            """
            SELECT payment_id, transaction_code, invoice_id, order_id, amount,
                   payment_method, status, failure_reason, confirmed_at,
                   created_at, updated_at
            FROM payments
            WHERE invoice_id = ? AND status = 'SUCCESS';
            """,
            (invoice_id,),
        ).fetchone()
        return dict(row) if row else None

    @staticmethod
    def insert_payment(conn: sqlite3.Connection, data: dict[str, Any]) -> dict[str, Any]:
        """Thêm mới bản ghi thanh toán."""
        conn.execute(
            """
            INSERT INTO payments (
                payment_id, transaction_code, invoice_id, order_id, amount,
                payment_method, status, failure_reason, confirmed_at,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                data["payment_id"],
                data["transaction_code"],
                data["invoice_id"],
                data.get("order_id"),
                data["amount"],
                data["payment_method"],
                data["status"],
                data.get("failure_reason"),
                data.get("confirmed_at"),
                data["created_at"],
                data["updated_at"],
            ),
        )
        return PaymentRepository.get_by_id(conn, data["payment_id"])  # type: ignore[return-value]

    @staticmethod
    def get_payment_summary(
        conn: sqlite3.Connection,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
    ) -> dict[str, Any]:
        """Tổng hợp số liệu giao dịch và doanh thu thực thu (chỉ tính status = 'SUCCESS')."""
        conditions: list[str] = []
        params: list[Any] = []
        if from_date:
            conditions.append("created_at >= ?")
            params.append(from_date.strip())
        if to_date:
            conditions.append("created_at <= ?")
            params.append(to_date.strip())

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

        row = conn.execute(
            f"""
            SELECT
                COUNT(*) AS total_transactions,
                COALESCE(SUM(CASE WHEN status = 'SUCCESS' THEN 1 ELSE 0 END), 0) AS success_transactions,
                COALESCE(SUM(CASE WHEN status = 'FAILED' THEN 1 ELSE 0 END), 0) AS failed_transactions,
                COALESCE(SUM(CASE WHEN status = 'PENDING' THEN 1 ELSE 0 END), 0) AS pending_transactions,
                COALESCE(SUM(CASE WHEN status = 'SUCCESS' THEN amount ELSE 0 END), 0) AS total_success_amount,
                COALESCE(SUM(CASE WHEN status = 'SUCCESS' AND payment_method = 'CASH' THEN amount ELSE 0 END), 0) AS cash_amount,
                COALESCE(SUM(CASE WHEN status = 'SUCCESS' AND payment_method = 'BANK_TRANSFER' THEN amount ELSE 0 END), 0) AS bank_transfer_amount
            FROM payments
            {where_clause};
            """,
            params,
        ).fetchone()
        return dict(row)
