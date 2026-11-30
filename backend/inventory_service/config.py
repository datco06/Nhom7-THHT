"""
config.py – Cấu hình Inventory Service.

Trách nhiệm:
    - Đọc các biến môi trường liên quan đến Inventory Service.
    - Sử dụng pydantic-settings để load file .env tự động.
    - Cung cấp đối tượng settings dùng chung trong toàn phân hệ.
"""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class InventorySettings(BaseSettings):
    """Cấu hình Inventory Service đọc từ biến môi trường hoặc file .env."""

    model_config = SettingsConfigDict(
        env_file=str(Path(__file__).resolve().parent.parent.parent / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Thông tin ứng dụng
    app_env: str = "development"
    app_version: str = "0.1.0"

    # Cổng dịch vụ
    inventory_port: int = 8002

    # URL các dịch vụ liên kết
    integration_service_url: str = "http://127.0.0.1:8000"
    sales_service_url: str = "http://127.0.0.1:8001"

    # Database
    database_dir: str = "backend/data"

    # HTTP client
    request_timeout: int = 10

    # Logging
    log_level: str = "INFO"

    @property
    def database_path(self) -> Path:
        """Đường dẫn tuyệt đối đến file database của Inventory Service (stock.db)."""
        root = Path(__file__).resolve().parent.parent.parent
        db_dir = root / self.database_dir
        db_dir.mkdir(parents=True, exist_ok=True)
        return db_dir / "stock.db"


settings = InventorySettings()
