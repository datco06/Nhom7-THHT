"""
integration_logger.py – Ghi nhật ký tích hợp (Integration Logs) an toàn.

Trách nhiệm:
    - Ghi lại từng cuộc gọi HTTP giữa Integration Service và các phân hệ vào integration.db.
    - Loại bỏ/che dữ liệu nhạy cảm (token, password, secret) trước khi lưu.
    - Không để lỗi ghi log làm hỏng hoặc rollback giao dịch nghiệp vụ đã thành công.
"""

import json
import logging
import uuid
from pathlib import Path
from typing import Any, Optional

from backend.common.database_utils import get_db_connection, transaction
from backend.common.utils import utc_now_iso

from .config import settings
from .repositories import IntegrationLogRepository

logger = logging.getLogger("integration_service.logger")

SENSITIVE_KEYS = {
    "password",
    "token",
    "secret",
    "secret_key",
    "authorization",
    "api_key",
    "service_token",
    "x-service-token",
    "x_service_token",
    "access_token",
    "refresh_token",
    "cookie",
    "pin",
    "otp",
}

MAX_PAYLOAD_CHARS = 4000


def _sanitize_value(value: Any) -> Any:
    """Đệ quy lọc bỏ dữ liệu nhạy cảm trong dict lồng nhau và list."""
    if isinstance(value, dict):
        return {
            k: ("***" if str(k).lower() in SENSITIVE_KEYS else _sanitize_value(v))
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [_sanitize_value(item) for item in value]
    return value


def _sanitize_payload(payload: Any) -> Optional[str]:
    """Chuyển payload thành JSON string hợp lệ, che dữ liệu nhạy cảm và giới hạn kích thước."""
    if payload is None:
        return None
    try:
        if isinstance(payload, str):
            if len(payload) <= MAX_PAYLOAD_CHARS:
                return payload
            return json.dumps(
                {"truncated": True, "original_length": len(payload), "preview": payload[: MAX_PAYLOAD_CHARS - 100]},
                ensure_ascii=False,
            )
        clean = _sanitize_value(payload)
        serialized = json.dumps(clean, ensure_ascii=False)
        if len(serialized) <= MAX_PAYLOAD_CHARS:
            return serialized
        return json.dumps(
            {
                "truncated": True,
                "original_length": len(serialized),
                "preview": serialized[: MAX_PAYLOAD_CHARS - 100],
            },
            ensure_ascii=False,
        )
    except Exception:
        return json.dumps({"unserializable": True}, ensure_ascii=False)


def log_http_call(
    correlation_id: str,
    target_service: str,
    operation: str,
    http_method: str,
    endpoint: str,
    status: str,
    order_id: Optional[str] = None,
    invoice_id: Optional[str] = None,
    request_payload: Any = None,
    response_payload: Any = None,
    http_status: Optional[int] = None,
    duration_ms: Optional[int] = None,
    error_message: Optional[str] = None,
    db_path: Optional[Path | str] = None,
) -> None:
    """
    Ghi một bản ghi nhật ký vào bảng integration_logs.
    Bắt ngoại lệ nội bộ để việc ghi log thất bại không làm gián đoạn workflow nghiệp vụ.
    """
    target_db = Path(db_path) if db_path else settings.database_path
    try:
        with get_db_connection(target_db) as conn:
            with transaction(conn):
                IntegrationLogRepository.insert_log(
                    conn=conn,
                    data={
                        "log_id": f"LOG-{uuid.uuid4().hex[:10].upper()}",
                        "correlation_id": correlation_id,
                        "order_id": order_id,
                        "invoice_id": invoice_id,
                        "source_service": "integration_service",
                        "target_service": target_service,
                        "operation": operation,
                        "http_method": http_method,
                        "endpoint": endpoint,
                        "request_payload": _sanitize_payload(request_payload),
                        "response_payload": _sanitize_payload(response_payload),
                        "http_status": http_status,
                        "duration_ms": max(0, int(duration_ms)) if duration_ms is not None else None,
                        "status": status,
                        "error_message": error_message,
                        "created_at": utc_now_iso(),
                    },
                )
    except Exception as exc:
        logger.warning(f"Failed to write integration log ({operation}): {exc}")
