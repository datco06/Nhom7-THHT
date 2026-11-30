"""
config.py – Cấu hình Integration Service.

Trách nhiệm:
    - Đọc các biến môi trường liên quan đến Integration Service.
    - Sử dụng pydantic-settings để load file .env tự động.
    - Cung cấp đối tượng settings dùng chung trong toàn phân hệ.
    - Tập trung URL của tất cả các phân hệ để api_client sử dụng.
"""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class IntegrationSettings(BaseSettings):
    """Cấu hình Integration Service đọc từ biến môi trường hoặc file .env."""

    model_config = SettingsConfigDict(
        env_file=str(Path(__file__).resolve().parent.parent.parent / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Thông tin ứng dụng
    app_env: str = "development"
    app_version: str = "0.1.0"

    # Cổng dịch vụ
    integration_port: int = 8000

    # URL tất cả các phân hệ
    sales_service_url: str = "http://127.0.0.1:8001"
    inventory_service_url: str = "http://127.0.0.1:8002"
    invoice_service_url: str = "http://127.0.0.1:8003"
    payment_service_url: str = "http://127.0.0.1:8004"

    # Database
    database_dir: str = "backend/data"

    # HTTP client
    request_timeout: int = 10

    # Logging
    log_level: str = "INFO"

    @property
    def database_path(self) -> Path:
        """Đường dẫn tuyệt đối đến file database của Integration Service."""
        root = Path(__file__).resolve().parent.parent.parent
        db_dir = root / self.database_dir
        db_dir.mkdir(parents=True, exist_ok=True)
        return db_dir / "integration.db"


settings = IntegrationSettings()
