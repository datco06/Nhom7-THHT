"""
database.py – Quản lý kết nối SQLite và khởi tạo cơ sở dữ liệu cho Sales Service.

Trách nhiệm:
    - Cung cấp kết nối SQLite tới sales.db.
    - Khởi tạo schema (bảng, ràng buộc, index) an toàn, idempotent.
    - Cung cấp hàm kiểm tra tính sẵn sàng (readiness).
"""

import sqlite3
from pathlib import Path
from backend.common.database_utils import create_connection, get_db_connection, transaction
from .config import settings
from .models import (
    CREATE_CUSTOMERS_TABLE,
    CREATE_ORDERS_TABLE,
    CREATE_ORDER_ITEMS_TABLE,
    CREATE_SALES_INDEXES,
)


def get_connection(db_path: Path | str | None = None) -> sqlite3.Connection:
    """
    Tạo và trả về một kết nối SQLite mới tới sales.db.
    Được cấu hình đầy đủ PRAGMA foreign_keys = ON, WAL mode, busy_timeout.
    """
    target_path = Path(db_path) if db_path else settings.database_path
    return create_connection(target_path)


def init_db(db_path: Path | str | None = None) -> None:
    """
    Khởi tạo cấu trúc bảng và index cho Sales Service nếu chưa tồn tại.
    Hàm này có tính idempotent: chạy nhiều lần không làm mất dữ liệu.
    """
    target_path = Path(db_path) if db_path else settings.database_path
    with get_db_connection(target_path) as conn:
        with transaction(conn):
            conn.execute(CREATE_CUSTOMERS_TABLE)
            conn.execute(CREATE_ORDERS_TABLE)
            conn.execute(CREATE_ORDER_ITEMS_TABLE)
            for idx_sql in CREATE_SALES_INDEXES:
                conn.execute(idx_sql)


def is_ready(db_path: Path | str | None = None) -> bool:
    """Kiểm tra xem database đã sẵn sàng phục vụ hay chưa."""
    target_path = Path(db_path) if db_path else settings.database_path
    try:
        with get_db_connection(target_path) as conn:
            conn.execute("SELECT 1 FROM customers LIMIT 1;")
            return True
    except Exception:
        return False
