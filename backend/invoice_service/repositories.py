"""
repositories.py – Tầng truy xuất dữ liệu (Repository Layer) cho Invoice Service.

Trách nhiệm:
    - Thực hiện mọi câu lệnh SQL tham số hóa tới invoice.db.
    - Hỗ trợ phân trang, lọc đa tiêu chí, cập nhật trạng thái có điều kiện.
    - Không chứa logic HTTP hoặc HTTPException.
    - Không truy cập database của bất kỳ phân hệ nào khác.
"""

import sqlite3
from typing import Any, Optional


class InvoiceRepository:
    """Repository thao tác trên bảng invoices trong invoice.db."""

    @staticmethod
    def list_invoices(
        conn: sqlite3.Connection,
        page: int = 1,
        page_size: int = 20,
        invoice_id: Optional[str] = None,
        order_id: Optional[str] = None,
        customer_id: Optional[str] = None,
        payment_status: Optional[str] = None,
        invoice_status: Optional[str] = None,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
    ) -> tuple[list[dict[str, Any]], int]:
        """Lấy danh sách hóa đơn phân trang và lọc trực tiếp bằng SQL."""
        conditions: list[str] = []
        params: list[Any] = []

        if invoice_id:
            conditions.append("invoice_id LIKE ?")
            params.append(f"%{invoice_id.strip()}%")
        if order_id:
            conditions.append("order_id LIKE ?")
            params.append(f"%{order_id.strip()}%")
        if customer_id:
            conditions.append("customer_id = ?")
            params.append(customer_id.strip())
        if payment_status:
            conditions.append("payment_status = ?")
            params.append(payment_status.strip())
        if invoice_status:
            conditions.append("invoice_status = ?")
            params.append(invoice_status.strip())
        if from_date:
            conditions.append("created_at >= ?")
            params.append(from_date.strip())
        if to_date:
            conditions.append("created_at <= ?")
            params.append(to_date.strip())

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

        total_items = conn.execute(
            f"SELECT COUNT(*) FROM invoices {where_clause};",
            params,
        ).fetchone()[0]

        offset = (page - 1) * page_size
        rows = conn.execute(
            f"""
            SELECT invoice_id, order_id, customer_id, total_amount,
                   payment_status, invoice_status, issued_at, paid_at,
                   created_at, updated_at
            FROM invoices
            {where_clause}
            ORDER BY created_at DESC, invoice_id DESC
            LIMIT ? OFFSET ?;
            """,
            [*params, page_size, offset],
        ).fetchall()
        return [dict(row) for row in rows], total_items

    @staticmethod
    def get_by_id(conn: sqlite3.Connection, invoice_id: str) -> Optional[dict[str, Any]]:
        """Tra cứu hóa đơn theo invoice_id."""
        row = conn.execute(
            """
            SELECT invoice_id, order_id, customer_id, total_amount,
                   payment_status, invoice_status, issued_at, paid_at,
                   created_at, updated_at
            FROM invoices
            WHERE invoice_id = ?;
            """,
            (invoice_id,),
        ).fetchone()
        return dict(row) if row else None

    @staticmethod
    def get_by_order_id(conn: sqlite3.Connection, order_id: str) -> Optional[dict[str, Any]]:
        """Tra cứu hóa đơn theo order_id."""
        row = conn.execute(
            """
            SELECT invoice_id, order_id, customer_id, total_amount,
                   payment_status, invoice_status, issued_at, paid_at,
                   created_at, updated_at
            FROM invoices
            WHERE order_id = ?;
            """,
            (order_id,),
        ).fetchone()
        return dict(row) if row else None

    @staticmethod
    def insert_invoice(conn: sqlite3.Connection, data: dict[str, Any]) -> dict[str, Any]:
        """Thêm bản ghi hóa đơn mới với payment_status='UNPAID', invoice_status='ACTIVE'."""
        conn.execute(
            """
            INSERT INTO invoices (
                invoice_id, order_id, customer_id, total_amount,
                payment_status, invoice_status, issued_at, paid_at,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, 'UNPAID', 'ACTIVE', ?, NULL, ?, ?);
            """,
            (
                data["invoice_id"],
                data["order_id"],
                data["customer_id"],
                data["total_amount"],
                data["issued_at"],
                data["created_at"],
                data["updated_at"],
            ),
        )
        return InvoiceRepository.get_by_id(conn, data["invoice_id"])  # type: ignore[return-value]

    @staticmethod
    def mark_as_paid_conditional(
        conn: sqlite3.Connection,
        invoice_id: str,
        paid_at: str,
        updated_at: str,
    ) -> bool:
        """
        Cập nhật trạng thái thanh toán từ UNPAID sang PAID có điều kiện:
        Chỉ cập nhật khi invoice_status = 'ACTIVE' và payment_status = 'UNPAID'.
        """
        cursor = conn.execute(
            """
            UPDATE invoices
            SET payment_status = 'PAID',
                paid_at = ?,
                updated_at = ?
            WHERE invoice_id = ?
              AND payment_status = 'UNPAID'
              AND invoice_status = 'ACTIVE';
            """,
            (paid_at, updated_at, invoice_id),
        )
        return cursor.rowcount == 1

    @staticmethod
    def cancel_invoice_conditional(
        conn: sqlite3.Connection,
        invoice_id: str,
        updated_at: str,
    ) -> bool:
        """
        Hủy hóa đơn có điều kiện:
        Chỉ cho phép hủy khi invoice_status = 'ACTIVE' và payment_status = 'UNPAID'.
        """
        cursor = conn.execute(
            """
            UPDATE invoices
            SET invoice_status = 'CANCELLED',
                updated_at = ?
            WHERE invoice_id = ?
              AND invoice_status = 'ACTIVE'
              AND payment_status = 'UNPAID';
            """,
            (updated_at, invoice_id),
        )
        return cursor.rowcount == 1

    @staticmethod
    def get_invoice_summary(conn: sqlite3.Connection) -> dict[str, Any]:
        """Tổng hợp số liệu thống kê hóa đơn."""
        row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_invoices,
                COALESCE(SUM(CASE WHEN invoice_status = 'ACTIVE' THEN 1 ELSE 0 END), 0) AS active_invoices,
                COALESCE(SUM(CASE WHEN invoice_status = 'CANCELLED' THEN 1 ELSE 0 END), 0) AS cancelled_invoices,
                COALESCE(SUM(CASE WHEN invoice_status = 'ACTIVE' AND payment_status = 'UNPAID' THEN 1 ELSE 0 END), 0) AS unpaid_invoices,
                COALESCE(SUM(CASE WHEN invoice_status = 'ACTIVE' AND payment_status = 'PAID' THEN 1 ELSE 0 END), 0) AS paid_invoices,
                COALESCE(SUM(CASE WHEN invoice_status = 'ACTIVE' THEN total_amount ELSE 0 END), 0) AS total_amount,
                COALESCE(SUM(CASE WHEN invoice_status = 'ACTIVE' AND payment_status = 'UNPAID' THEN total_amount ELSE 0 END), 0) AS unpaid_amount,
                COALESCE(SUM(CASE WHEN invoice_status = 'ACTIVE' AND payment_status = 'PAID' THEN total_amount ELSE 0 END), 0) AS paid_amount
            FROM invoices;
            """
        ).fetchone()
        return dict(row)
