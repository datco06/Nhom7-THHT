"""
repositories.py – Tầng truy xuất dữ liệu (Repository Layer) cho Inventory Service.

Trách nhiệm:
    - Thực hiện mọi câu lệnh SQL tham số hóa tới stock.db.
    - Hỗ trợ cập nhật tồn kho có điều kiện chống bán vượt tồn kho (stock_quantity >= ?).
    - Không chứa logic HTTP hoặc HTTPException.
    - Không tự commit khi đang nằm trong một transaction nghiệp vụ chung.
"""

import sqlite3
from typing import Any, Optional


class ProductRepository:
    """Repository thao tác trên bảng products trong stock.db."""

    @staticmethod
    def list_products(
        conn: sqlite3.Connection,
        page: int = 1,
        page_size: int = 20,
        search: Optional[str] = None,
        category: Optional[str] = None,
        is_active: Optional[int] = None,
        stock_status: Optional[str] = None,
        low_stock_threshold: int = 5,
    ) -> tuple[list[dict[str, Any]], int]:
        """Lấy danh sách sản phẩm phân trang và lọc trực tiếp bằng SQL."""
        conditions: list[str] = []
        params: list[Any] = []

        if search:
            like = f"%{search.strip()}%"
            conditions.append("(product_id LIKE ? OR sku LIKE ? OR name LIKE ?)")
            params.extend([like, like, like])

        if category:
            conditions.append("category = ?")
            params.append(category.strip())

        if is_active is not None:
            conditions.append("is_active = ?")
            params.append(is_active)

        if stock_status == "OUT_OF_STOCK":
            conditions.append("stock_quantity = 0")
        elif stock_status == "LOW_STOCK":
            conditions.append("stock_quantity > 0 AND stock_quantity <= ?")
            params.append(low_stock_threshold)
        elif stock_status == "IN_STOCK":
            conditions.append("stock_quantity > ?")
            params.append(low_stock_threshold)

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

        total_items = conn.execute(
            f"SELECT COUNT(*) FROM products {where_clause};",
            params,
        ).fetchone()[0]

        offset = (page - 1) * page_size
        rows = conn.execute(
            f"""
            SELECT product_id, sku, name, category, description, price, stock_quantity,
                   unit, image_url, is_active, created_at, updated_at
            FROM products
            {where_clause}
            ORDER BY created_at DESC, product_id ASC
            LIMIT ? OFFSET ?;
            """,
            [*params, page_size, offset],
        ).fetchall()
        return [dict(row) for row in rows], total_items

    @staticmethod
    def get_by_id(conn: sqlite3.Connection, product_id: str) -> Optional[dict[str, Any]]:
        """Tra cứu sản phẩm theo product_id."""
        row = conn.execute(
            """
            SELECT product_id, sku, name, category, description, price, stock_quantity,
                   unit, image_url, is_active, created_at, updated_at
            FROM products
            WHERE product_id = ?;
            """,
            (product_id,),
        ).fetchone()
        return dict(row) if row else None

    @staticmethod
    def get_by_sku(conn: sqlite3.Connection, sku: str) -> Optional[dict[str, Any]]:
        """Tra cứu sản phẩm theo SKU."""
        row = conn.execute(
            """
            SELECT product_id, sku, name, category, description, price, stock_quantity,
                   unit, image_url, is_active, created_at, updated_at
            FROM products
            WHERE sku = ?;
            """,
            (sku,),
        ).fetchone()
        return dict(row) if row else None

    @staticmethod
    def create(conn: sqlite3.Connection, data: dict[str, Any]) -> dict[str, Any]:
        """Thêm mới bản ghi sản phẩm vào products."""
        conn.execute(
            """
            INSERT INTO products (
                product_id, sku, name, category, description,
                price, stock_quantity, unit, image_url, is_active,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?);
            """,
            (
                data["product_id"],
                data["sku"],
                data["name"],
                data.get("category"),
                data.get("description"),
                data["price"],
                data["stock_quantity"],
                data.get("unit"),
                data.get("image_url"),
                data["created_at"],
                data["updated_at"],
            ),
        )
        return ProductRepository.get_by_id(conn, data["product_id"])  # type: ignore[return-value]

    @staticmethod
    def update(
        conn: sqlite3.Connection,
        product_id: str,
        updates: dict[str, Any],
        updated_at: str,
    ) -> Optional[dict[str, Any]]:
        """Cập nhật thông tin sản phẩm (tuyệt đối không cho phép sửa stock_quantity)."""
        allowed_fields = {"sku", "name", "category", "description", "price", "unit", "image_url", "is_active"}
        set_clauses: list[str] = []
        params: list[Any] = []

        for field, value in updates.items():
            if field in allowed_fields:
                set_clauses.append(f"{field} = ?")
                params.append(value)

        set_clauses.append("updated_at = ?")
        params.append(updated_at)
        params.append(product_id)

        conn.execute(
            f"UPDATE products SET {', '.join(set_clauses)} WHERE product_id = ?;",
            params,
        )
        return ProductRepository.get_by_id(conn, product_id)

    @staticmethod
    def add_stock_atomic(
        conn: sqlite3.Connection,
        product_id: str,
        quantity: int,
        updated_at: str,
    ) -> bool:
        """Cộng tồn kho (dùng cho IMPORT hoặc RESTORE)."""
        cursor = conn.execute(
            """
            UPDATE products
            SET stock_quantity = stock_quantity + ?, updated_at = ?
            WHERE product_id = ?;
            """,
            (quantity, updated_at, product_id),
        )
        return cursor.rowcount == 1

    @staticmethod
    def deduct_stock_atomic(
        conn: sqlite3.Connection,
        product_id: str,
        quantity: int,
        updated_at: str,
    ) -> bool:
        """
        Trừ tồn kho có điều kiện chống bán vượt tồn kho:
        Chỉ trừ khi sản phẩm đang hoạt động và stock_quantity >= quantity.
        """
        cursor = conn.execute(
            """
            UPDATE products
            SET stock_quantity = stock_quantity - ?, updated_at = ?
            WHERE product_id = ? AND is_active = 1 AND stock_quantity >= ?;
            """,
            (quantity, updated_at, product_id, quantity),
        )
        return cursor.rowcount == 1

    @staticmethod
    def get_inventory_summary(
        conn: sqlite3.Connection,
        low_stock_threshold: int = 5,
    ) -> dict[str, Any]:
        """Tổng hợp chỉ số kho hàng phục vụ Dashboard."""
        row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_products,
                COALESCE(SUM(CASE WHEN is_active = 1 THEN 1 ELSE 0 END), 0) AS active_products,
                COALESCE(SUM(stock_quantity), 0) AS total_stock_quantity,
                COALESCE(SUM(CASE WHEN stock_quantity = 0 THEN 1 ELSE 0 END), 0) AS out_of_stock_products,
                COALESCE(SUM(CASE WHEN stock_quantity > 0 AND stock_quantity <= ? THEN 1 ELSE 0 END), 0) AS low_stock_products
            FROM products;
            """,
            (low_stock_threshold,),
        ).fetchone()

        low_rows = conn.execute(
            """
            SELECT product_id, sku, name, category, description, price, stock_quantity,
                   unit, image_url, is_active, created_at, updated_at
            FROM products
            WHERE is_active = 1 AND stock_quantity <= ?
            ORDER BY stock_quantity ASC, product_id ASC
            LIMIT 10;
            """,
            (low_stock_threshold,),
        ).fetchall()

        return {
            "total_products": row["total_products"],
            "active_products": row["active_products"],
            "total_stock_quantity": row["total_stock_quantity"],
            "out_of_stock_products": row["out_of_stock_products"],
            "low_stock_products": row["low_stock_products"],
            "low_stock_threshold": low_stock_threshold,
            "low_stock_items": [dict(r) for r in low_rows],
        }


class StockMovementRepository:
    """Repository thao tác trên bảng stock_movements trong stock.db."""

    @staticmethod
    def insert_movement(conn: sqlite3.Connection, data: dict[str, Any]) -> None:
        """Ghi nhận một bản ghi biến động kho."""
        conn.execute(
            """
            INSERT INTO stock_movements (
                movement_id, operation_id, product_id, order_id,
                movement_type, quantity, stock_before, stock_after,
                reason, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                data["movement_id"],
                data["operation_id"],
                data["product_id"],
                data.get("order_id"),
                data["movement_type"],
                data["quantity"],
                data["stock_before"],
                data["stock_after"],
                data.get("reason"),
                data["created_at"],
            ),
        )

    @staticmethod
    def get_by_operation_id(conn: sqlite3.Connection, operation_id: str) -> list[dict[str, Any]]:
        """
        Tra cứu các bản ghi biến động kho thuộc một operation_id (hỗ trợ cả đơn dòng và đa dòng).
        """
        escaped_prefix = operation_id.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "::%"
        rows = conn.execute(
            """
            SELECT movement_id, operation_id, product_id, order_id, movement_type,
                   quantity, stock_before, stock_after, reason, created_at
            FROM stock_movements
            WHERE operation_id = ? OR operation_id LIKE ? ESCAPE '\\'
            ORDER BY created_at ASC, movement_id ASC;
            """,
            (operation_id, escaped_prefix),
        ).fetchall()
        return [dict(row) for row in rows]

    @staticmethod
    def get_exported_and_restored_qty(
        conn: sqlite3.Connection,
        order_id: str,
        product_id: str,
    ) -> tuple[int, int]:
        """Tính tổng số lượng đã EXPORT và đã RESTORE cho một (order_id, product_id)."""
        row = conn.execute(
            """
            SELECT
                COALESCE(SUM(CASE WHEN movement_type = 'EXPORT' THEN quantity ELSE 0 END), 0) AS total_exported,
                COALESCE(SUM(CASE WHEN movement_type = 'RESTORE' THEN quantity ELSE 0 END), 0) AS total_restored
            FROM stock_movements
            WHERE order_id = ? AND product_id = ?;
            """,
            (order_id, product_id),
        ).fetchone()
        return row["total_exported"], row["total_restored"]

    @staticmethod
    def list_movements(
        conn: sqlite3.Connection,
        page: int = 1,
        page_size: int = 20,
        product_id: Optional[str] = None,
        order_id: Optional[str] = None,
        operation_id: Optional[str] = None,
        movement_type: Optional[str] = None,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
    ) -> tuple[list[dict[str, Any]], int]:
        """Tra cứu lịch sử biến động kho có phân trang và lọc đa tiêu chí."""
        conditions: list[str] = []
        params: list[Any] = []

        if product_id:
            conditions.append("product_id = ?")
            params.append(product_id.strip())
        if order_id:
            conditions.append("order_id = ?")
            params.append(order_id.strip())
        if operation_id:
            escaped_op = operation_id.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            conditions.append("(operation_id = ? OR operation_id LIKE ? ESCAPE '\\')")
            params.extend([operation_id.strip(), f"{escaped_op}::%"])
        if movement_type:
            conditions.append("movement_type = ?")
            params.append(movement_type.strip())
        if from_date:
            conditions.append("created_at >= ?")
            params.append(from_date.strip())
        if to_date:
            conditions.append("created_at <= ?")
            params.append(to_date.strip())

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

        total_items = conn.execute(
            f"SELECT COUNT(*) FROM stock_movements {where_clause};",
            params,
        ).fetchone()[0]

        offset = (page - 1) * page_size
        rows = conn.execute(
            f"""
            SELECT movement_id, operation_id, product_id, order_id, movement_type,
                   quantity, stock_before, stock_after, reason, created_at
            FROM stock_movements
            {where_clause}
            ORDER BY created_at DESC, movement_id DESC
            LIMIT ? OFFSET ?;
            """,
            [*params, page_size, offset],
        ).fetchall()
        return [dict(row) for row in rows], total_items
