"""
database.py – Quản lý kết nối SQLite cho Integration Service.

Trách nhiệm:
    - Khởi tạo kết nối đến file integration.db.
    - Lưu trữ nhật ký tích hợp (Integration Logs) giữa các phân hệ.
    - Cung cấp hàm lấy kết nối database để sử dụng trong integration_logger.

Lưu ý:
    - Chưa định nghĩa bảng (schema) trong giai đoạn này.
    - Việc tạo bảng Integration_Logs sẽ được thực hiện ở nhiệm vụ tiếp theo.
    - Integration Service là phân hệ duy nhất không lưu dữ liệu nghiệp vụ
      mà chỉ lưu nhật ký giao tiếp giữa các phân hệ.
"""

import sqlite3
from pathlib import Path
from .config import settings


def get_connection() -> sqlite3.Connection:
    """
    Tạo và trả về một kết nối SQLite đến integration.db.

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
    Khởi tạo database – sẽ tạo bảng Integration_Logs khi schema được định nghĩa.

    Lưu ý:
        - Hiện tại chỉ kiểm tra kết nối và ghi nhận trạng thái.
        - Sẽ chứa các câu lệnh CREATE TABLE ở nhiệm vụ thiết kế CSDL.
    """
    conn = get_connection()
    try:
        pass
    finally:
        conn.close()
