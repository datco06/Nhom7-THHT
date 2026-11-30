"""
database.py – Quản lý kết nối SQLite cho Inventory Service.

Trách nhiệm:
    - Khởi tạo kết nối đến file inventory.db.
    - Cung cấp hàm lấy kết nối database để sử dụng trong routes/services.
    - Đảm bảo tạo thư mục data/ nếu chưa tồn tại.

Lưu ý:
    - Chưa định nghĩa bảng (schema) trong giai đoạn này.
    - Việc tạo bảng và migration sẽ được thực hiện ở nhiệm vụ tiếp theo.
    - Sử dụng sqlite3 từ thư viện chuẩn Python, không cần cài thêm package.
"""

import sqlite3
from pathlib import Path
from .config import settings


def get_connection() -> sqlite3.Connection:
    """
    Tạo và trả về một kết nối SQLite đến inventory.db.

    Returns:
        sqlite3.Connection: Kết nối đến database.
    """
    db_path: Path = settings.database_path
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def init_db() -> None:
    """
    Khởi tạo database – sẽ tạo bảng khi schema được định nghĩa.

    Lưu ý:
        - Hiện tại chỉ kiểm tra kết nối và ghi nhận trạng thái.
        - Sẽ chứa các câu lệnh CREATE TABLE ở nhiệm vụ thiết kế CSDL.
    """
    conn = get_connection()
    try:
        pass
    finally:
        conn.close()
