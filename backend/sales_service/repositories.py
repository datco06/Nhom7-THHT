"""
repositories.py – Tầng truy xuất dữ liệu (Repository Layer) cho Sales Service.

Trách nhiệm:
    - Thực hiện mọi câu lệnh SQL tham số hóa tới sales.db.
    - Không chứa logic HTTP hoặc HTTPException.
    - Không truy cập database của bất kỳ phân hệ nào khác.
"""

import sqlite3
from typing import Any, Optional


class CustomerRepository:
    """Repository thao tác trên bảng customers trong sales.db."""

    @staticmethod
    def list_customers(
        conn: sqlite3.Connection,
        page: int = 1,
        page_size: int = 20,
        search: Optional[str] = None,
        is_active: Optional[int] = None,
    ) -> tuple[list[dict[str, Any]], int]:
        """
        Lấy danh sách khách hàng có phân trang và lọc trực tiếp bằng SQL.
        Tìm kiếm theo customer_id, name hoặc phone.
        """
        conditions: list[str] = []
        params: list[Any] = []

        if search:
            like_pattern = f"%{search.strip()}%"
            conditions.append("(customer_id LIKE ? OR name LIKE ? OR phone LIKE ?)")
            params.extend([like_pattern, like_pattern, like_pattern])

        if is_active is not None:
            conditions.append("is_active = ?")
            params.append(is_active)

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

        count_sql = f"SELECT COUNT(*) FROM customers {where_clause};"
        total_items = conn.execute(count_sql, params).fetchone()[0]

        offset = (page - 1) * page_size
        query_sql = f"""
            SELECT customer_id, name, phone, email, address, is_active, created_at, updated_at
            FROM customers
            {where_clause}
            ORDER BY created_at DESC, customer_id ASC
            LIMIT ? OFFSET ?;
        """
        rows = conn.execute(query_sql, [*params, page_size, offset]).fetchall()
        return [dict(row) for row in rows], total_items

    @staticmethod
    def get_by_id(conn: sqlite3.Connection, customer_id: str) -> Optional[dict[str, Any]]:
        """Tra cứu khách hàng theo customer_id."""
        row = conn.execute(
            """
            SELECT customer_id, name, phone, email, address, is_active, created_at, updated_at
            FROM customers
            WHERE customer_id = ?;
            """,
            (customer_id,),
        ).fetchone()
        return dict(row) if row else None

    @staticmethod
    def create(
        conn: sqlite3.Connection,
        customer_id: str,
        name: str,
        phone: Optional[str],
        email: Optional[str],
        address: Optional[str],
        created_at: str,
        updated_at: str,
    ) -> dict[str, Any]:
        """Thêm bản ghi khách hàng mới."""
        conn.execute(
            """
            INSERT INTO customers (customer_id, name, phone, email, address, is_active, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, 1, ?, ?);
            """,
            (customer_id, name, phone, email, address, created_at, updated_at),
        )
        return {
            "customer_id": customer_id,
            "name": name,
            "phone": phone,
            "email": email,
            "address": address,
            "is_active": 1,
            "created_at": created_at,
            "updated_at": updated_at,
        }

    @staticmethod
    def update(
        conn: sqlite3.Connection,
        customer_id: str,
        updates: dict[str, Any],
        updated_at: str,
    ) -> Optional[dict[str, Any]]:
        """Cập nhật một phần thông tin khách hàng."""
        allowed_fields = {"name", "phone", "email", "address", "is_active"}
        set_clauses: list[str] = []
        params: list[Any] = []

        for field, value in updates.items():
            if field in allowed_fields:
                set_clauses.append(f"{field} = ?")
                params.append(value)

        set_clauses.append("updated_at = ?")
        params.append(updated_at)
        params.append(customer_id)

        sql = f"UPDATE customers SET {', '.join(set_clauses)} WHERE customer_id = ?;"
        conn.execute(sql, params)
        return CustomerRepository.get_by_id(conn, customer_id)


class OrderRepository:
    """Repository thao tác trên bảng orders và order_items trong sales.db."""

    @staticmethod
    def list_orders(
        conn: sqlite3.Connection,
        page: int = 1,
        page_size: int = 20,
        order_id: Optional[str] = None,
        customer_id: Optional[str] = None,
        status: Optional[str] = None,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
    ) -> tuple[list[dict[str, Any]], int]:
        """Lấy danh sách đơn hàng có phân trang và bộ lọc."""
        conditions: list[str] = []
        params: list[Any] = []

        if order_id:
            conditions.append("o.order_id LIKE ?")
            params.append(f"%{order_id.strip()}%")
        if customer_id:
            conditions.append("o.customer_id = ?")
            params.append(customer_id.strip())
        if status:
            conditions.append("o.status = ?")
            params.append(status.strip())
        if from_date:
            conditions.append("o.created_at >= ?")
            params.append(from_date.strip())
        if to_date:
            conditions.append("o.created_at <= ?")
            params.append(to_date.strip())

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

        count_sql = f"SELECT COUNT(*) FROM orders o {where_clause};"
        total_items = conn.execute(count_sql, params).fetchone()[0]

        offset = (page - 1) * page_size
        query_sql = f"""
            SELECT
                o.order_id, o.customer_id, o.total_amount, o.status, o.note,
                o.created_at, o.updated_at,
                c.name AS customer_name, c.phone AS customer_phone,
                c.email AS customer_email, c.address AS customer_address
            FROM orders o
            LEFT JOIN customers c ON o.customer_id = c.customer_id
            {where_clause}
            ORDER BY o.created_at DESC, o.order_id DESC
            LIMIT ? OFFSET ?;
        """
        rows = conn.execute(query_sql, [*params, page_size, offset]).fetchall()

        results: list[dict[str, Any]] = []
        for row in rows:
            r = dict(row)
            oid = r["order_id"]
            items = OrderRepository.get_items_by_order_id(conn, oid)
            results.append(
                {
                    "order_id": oid,
                    "customer_id": r["customer_id"],
                    "customer": {
                        "customer_id": r["customer_id"],
                        "name": r["customer_name"] or "",
                        "phone": r["customer_phone"],
                        "email": r["customer_email"],
                        "address": r["customer_address"],
                    }
                    if r["customer_name"] is not None
                    else None,
                    "total_amount": r["total_amount"],
                    "status": r["status"],
                    "note": r["note"],
                    "items": items,
                    "created_at": r["created_at"],
                    "updated_at": r["updated_at"],
                }
            )
        return results, total_items

    @staticmethod
    def get_items_by_order_id(conn: sqlite3.Connection, order_id: str) -> list[dict[str, Any]]:
        """Lấy danh sách dòng sản phẩm của một đơn hàng."""
        rows = conn.execute(
            """
            SELECT item_id, order_id, product_id, product_name, quantity, unit_price, subtotal, created_at
            FROM order_items
            WHERE order_id = ?
            ORDER BY item_id ASC;
            """,
            (order_id,),
        ).fetchall()
        return [dict(row) for row in rows]

    @staticmethod
    def get_by_id(conn: sqlite3.Connection, order_id: str) -> Optional[dict[str, Any]]:
        """Lấy chi tiết đơn hàng kèm thông tin khách hàng và danh sách order_items."""
        row = conn.execute(
            """
            SELECT
                o.order_id, o.customer_id, o.total_amount, o.status, o.note,
                o.created_at, o.updated_at,
                c.name AS customer_name, c.phone AS customer_phone,
                c.email AS customer_email, c.address AS customer_address
            FROM orders o
            LEFT JOIN customers c ON o.customer_id = c.customer_id
            WHERE o.order_id = ?;
            """,
            (order_id,),
        ).fetchone()
        if not row:
            return None

        r = dict(row)
        items = OrderRepository.get_items_by_order_id(conn, order_id)
        return {
            "order_id": r["order_id"],
            "customer_id": r["customer_id"],
            "customer": {
                "customer_id": r["customer_id"],
                "name": r["customer_name"] or "",
                "phone": r["customer_phone"],
                "email": r["customer_email"],
                "address": r["customer_address"],
            }
            if r["customer_name"] is not None
            else None,
            "total_amount": r["total_amount"],
            "status": r["status"],
            "note": r["note"],
            "items": items,
            "created_at": r["created_at"],
            "updated_at": r["updated_at"],
        }

    @staticmethod
    def insert_order(
        conn: sqlite3.Connection,
        order_id: str,
        customer_id: str,
        total_amount: int,
        status: str,
        note: Optional[str],
        created_at: str,
        updated_at: str,
    ) -> None:
        """Chèn bản ghi vào bảng orders."""
        conn.execute(
            """
            INSERT INTO orders (order_id, customer_id, total_amount, status, note, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?);
            """,
            (order_id, customer_id, total_amount, status, note, created_at, updated_at),
        )

    @staticmethod
    def insert_order_item(
        conn: sqlite3.Connection,
        order_id: str,
        product_id: str,
        product_name: str,
        quantity: int,
        unit_price: int,
        subtotal: int,
        created_at: str,
    ) -> None:
        """Chèn một dòng sản phẩm vào bảng order_items."""
        conn.execute(
            """
            INSERT INTO order_items (order_id, product_id, product_name, quantity, unit_price, subtotal, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?);
            """,
            (order_id, product_id, product_name, quantity, unit_price, subtotal, created_at),
        )

    @staticmethod
    def update_status_conditional(
        conn: sqlite3.Connection,
        order_id: str,
        expected_current_status: str,
        new_status: str,
        note: Optional[str],
        updated_at: str,
    ) -> bool:
        """
        Cập nhật trạng thái có điều kiện theo trạng thái hiện tại để tránh race condition.
        Returns: True nếu cập nhật thành công 1 dòng, False nếu trạng thái đã bị thay đổi trước đó.
        """
        if note is not None:
            cursor = conn.execute(
                """
                UPDATE orders
                SET status = ?, note = ?, updated_at = ?
                WHERE order_id = ? AND status = ?;
                """,
                (new_status, note, updated_at, order_id, expected_current_status),
            )
        else:
            cursor = conn.execute(
                """
                UPDATE orders
                SET status = ?, updated_at = ?
                WHERE order_id = ? AND status = ?;
                """,
                (new_status, updated_at, order_id, expected_current_status),
            )
        return cursor.rowcount == 1

    @staticmethod
    def get_sales_summary(conn: sqlite3.Connection, recent_limit: int = 5) -> dict[str, Any]:
        """Tổng hợp số liệu thống kê cho Sales Service (không coi là doanh thu thực thu)."""
        total_orders = conn.execute("SELECT COUNT(*) FROM orders;").fetchone()[0]

        status_rows = conn.execute(
            "SELECT status, COUNT(*) as cnt FROM orders GROUP BY status;"
        ).fetchall()
        orders_by_status = {row["status"]: row["cnt"] for row in status_rows}

        # Tổng giá trị các đơn hàng hợp lệ (CONFIRMED + COMPLETED)
        val_row = conn.execute(
            "SELECT COALESCE(SUM(total_amount), 0) FROM orders WHERE status IN ('CONFIRMED', 'COMPLETED');"
        ).fetchone()
        total_order_value = val_row[0] if val_row else 0

        recent_rows = conn.execute(
            """
            SELECT o.order_id, o.customer_id, c.name AS customer_name, o.total_amount, o.status, o.created_at
            FROM orders o
            LEFT JOIN customers c ON o.customer_id = c.customer_id
            ORDER BY o.created_at DESC, o.order_id DESC
            LIMIT ?;
            """,
            (recent_limit,),
        ).fetchall()

        return {
            "total_orders": total_orders,
            "orders_by_status": orders_by_status,
            "total_order_value": total_order_value,
            "recent_orders": [dict(r) for r in recent_rows],
        }
