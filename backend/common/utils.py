"""
utils.py – Hàm tiện ích dùng chung cho hệ thống MiniERP.

Trách nhiệm:
    - Cung cấp các hàm tái sử dụng không thuộc về một phân hệ cụ thể.
    - Hỗ trợ xử lý đường dẫn file, thời gian, chuỗi, v.v.

Lưu ý:
    - Chỉ chứa logic thuần túy, không phụ thuộc vào FastAPI hay database.
    - Mở rộng thêm hàm khi triển khai nghiệp vụ ở các nhiệm vụ tiếp theo.
"""

from pathlib import Path
from datetime import datetime, timezone


def get_project_root() -> Path:
    """
    Trả về đường dẫn tuyệt đối đến thư mục gốc của dự án.

    Sử dụng pathlib để tương thích macOS, Windows và Linux.
    """
    # utils.py nằm tại: <root>/backend/common/utils.py
    return Path(__file__).resolve().parent.parent.parent


def get_database_dir() -> Path:
    """
    Trả về đường dẫn thư mục chứa các file database SQLite.

    Đọc từ cấu hình; mặc định là <project_root>/backend/data/.
    """
    # Import tại đây để tránh circular import nếu config cũng dùng utils
    from pathlib import Path as _Path
    import os

    db_dir_env = os.getenv("DATABASE_DIR", "backend/data")
    db_path = get_project_root() / db_dir_env
    db_path.mkdir(parents=True, exist_ok=True)
    return db_path


def utc_now() -> datetime:
    """Trả về thời điểm hiện tại theo UTC (timezone-aware)."""
    return datetime.now(tz=timezone.utc)


def utc_now_iso() -> str:
    """Trả về thời điểm hiện tại theo UTC dưới dạng ISO 8601."""
    return utc_now().isoformat()


def build_db_url(db_filename: str) -> str:
    """
    Xây dựng SQLite connection URL từ tên file database.

    Args:
        db_filename: Tên file, ví dụ 'sales.db'.

    Returns:
        Chuỗi URL dạng 'sqlite:///path/to/data/sales.db'.
    """
    db_path = get_database_dir() / db_filename
    return f"sqlite:///{db_path}"
