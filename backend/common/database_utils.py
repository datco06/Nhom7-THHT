"""
database_utils.py – Lớp và hàm tiện ích quản lý kết nối SQLite dùng chung.

Trách nhiệm:
    - Quản lý kết nối SQLite một cách an toàn và nhất quán.
    - Bật các PRAGMA bắt buộc: foreign_keys=ON, journal_mode=WAL, busy_timeout=5000.
    - Cung cấp context manager cho transaction (commit tự động, rollback khi gặp lỗi).
    - Cung cấp context manager lấy kết nối ngắn hạn, đảm bảo đóng kết nối sau khi dùng.
    - KHÔNG tạo kết nối toàn cục dùng chung giữa các request / luồng.
"""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Generator


def create_connection(db_path: Path | str, busy_timeout_ms: int = 5000) -> sqlite3.Connection:
    """
    Tạo một kết nối SQLite mới với cấu hình tiêu chuẩn an toàn:
        - PRAGMA foreign_keys = ON (bắt buộc toàn vẹn quan hệ nội bộ)
        - PRAGMA journal_mode = WAL (hỗ trợ đọc ghi đồng thời tốt hơn)
        - PRAGMA busy_timeout = 5000 (chờ khóa tối đa 5s tránh database locked)
        - row_factory = sqlite3.Row (truy xuất cột theo tên)

    Args:
        db_path: Đường dẫn đến file database.
        busy_timeout_ms: Thời gian chờ khóa tính bằng mili-giây.

    Returns:
        sqlite3.Connection: Kết nối SQLite đã cấu hình.
    """
    path = Path(db_path)
    # Đảm bảo thư mục cha tồn tại
    path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(path), timeout=busy_timeout_ms / 1000.0)
    conn.row_factory = sqlite3.Row
    # Bật khóa ngoại và chế độ WAL
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute(f"PRAGMA busy_timeout = {busy_timeout_ms};")
    return conn


@contextmanager
def get_db_connection(db_path: Path | str) -> Generator[sqlite3.Connection, None, None]:
    """
    Context manager cung cấp một kết nối SQLite ngắn hạn và tự động đóng khi hoàn tất.

    Sử dụng:
        with get_db_connection(settings.database_path) as conn:
            cursor = conn.execute("SELECT 1")
    """
    conn = create_connection(db_path)
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def transaction(conn: sqlite3.Connection) -> Generator[sqlite3.Connection, None, None]:
    """
    Context manager quản lý Transaction SQLite an toàn:
        - Tự động COMMIT khi khối lệnh hoàn tất không có lỗi.
        - Tự động ROLLBACK khi có ngoại lệ xảy ra.

    Sử dụng:
        with get_db_connection(db_path) as conn:
            with transaction(conn):
                conn.execute("INSERT ...")
                conn.execute("UPDATE ...")
    """
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise


@contextmanager
def immediate_transaction(conn: sqlite3.Connection) -> Generator[sqlite3.Connection, None, None]:
    """
    Context manager quản lý Transaction SQLite với BEGIN IMMEDIATE.

    Lấy write lock ngay khi bắt đầu transaction để tuần tự hóa các thao tác
    ghi cạnh tranh (ví dụ: xuất kho, hoàn kho đồng thời, chống trùng operation_id).
    """
    conn.execute("BEGIN IMMEDIATE;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def check_db_ready(db_path: Path | str) -> bool:
    """
    Kiểm tra nhanh xem database có thể kết nối và thực thi truy vấn cơ bản hay không.

    Returns:
        True nếu kết nối và chạy 'SELECT 1' thành công, ngược lại False.
    """
    try:
        with get_db_connection(db_path) as conn:
            cursor = conn.execute("SELECT 1;")
            result = cursor.fetchone()
            return result is not None and result[0] == 1
    except Exception:
        return False
