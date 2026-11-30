"""
Unit tests cho Integration Logger:
- Che dữ liệu nhạy cảm trong JSON lồng nhau và danh sách
- Giới hạn kích thước payload nhưng vẫn giữ JSON hợp lệ
- Ghi log SUCCESS / FAILED / TIMEOUT với duration_ms >= 0
- Lỗi ghi log không làm sập luồng gọi
"""

import json

import pytest

from backend.common.database_utils import get_db_connection
from backend.integration_service.database import init_db
from backend.integration_service.integration_logger import (
    _sanitize_payload,
    log_http_call,
)


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    from backend.integration_service.config import settings

    monkeypatch.setattr(settings, "database_dir", str(tmp_path))
    init_db()
    yield tmp_path / "integration.db"


def test_sanitize_nested_payload_and_list():
    raw = {
        "order_id": "ORD-1",
        "auth": {"token": "secret-tok", "api_key": "k-123"},
        "items": [{"product_id": "P1", "password": "pw1"}],
    }
    sanitized = json.loads(_sanitize_payload(raw))
    assert sanitized["order_id"] == "ORD-1"
    assert sanitized["auth"]["token"] == "***"
    assert sanitized["auth"]["api_key"] == "***"
    assert sanitized["items"][0]["password"] == "***"


def test_sanitize_large_payload_keeps_valid_json():
    huge = {"data": "A" * 6000}
    sanitized = json.loads(_sanitize_payload(huge))
    assert sanitized["truncated"] is True
    assert sanitized["original_length"] > 4000


def test_log_http_call_records_and_handles_db_error(temp_db):
    log_http_call(
        correlation_id="CORR-LOG-1",
        target_service="sales_service",
        operation="create_order",
        http_method="POST",
        endpoint="/internal/orders",
        status="SUCCESS",
        http_status=201,
        duration_ms=-5,
        request_payload={"token": "abc", "customer_id": "C1"},
    )
    with get_db_connection(temp_db) as conn:
        row = conn.execute("SELECT * FROM integration_logs WHERE correlation_id = 'CORR-LOG-1'").fetchone()
        assert row is not None
        assert row["duration_ms"] == 0
        assert json.loads(row["request_payload"])["token"] == "***"

    # Ghi log vào đường dẫn không hợp lệ không được ném exception
    log_http_call(
        correlation_id="CORR-ERR",
        target_service="sales_service",
        operation="op",
        http_method="GET",
        endpoint="/internal/x",
        status="FAILED",
        db_path="/nonexistent_dir_xyz/bad.db",
    )
