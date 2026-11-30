"""
responses.py – Chuẩn hóa cấu trúc response trả về từ các API theo API Contract NV03.

Trách nhiệm:
    - Định nghĩa hàm tiện ích tạo response JSON nhất quán theo Envelope chuẩn:
      { "success", "message", "data", "correlation_id" }
    - Hỗ trợ chuẩn phân trang PaginatedData.
"""

import math
from typing import Any, Optional


def success_response(
    data: Any = None,
    message: str = "Thao tác thành công",
    correlation_id: Optional[str] = None,
) -> dict:
    """Tạo response thành công chuẩn hóa theo Envelope API Contract."""
    return {
        "success": True,
        "message": message,
        "data": data,
        "correlation_id": correlation_id,
    }


def paginated_response(
    items: list[Any],
    page: int,
    page_size: int,
    total_items: int,
    message: str = "Lấy danh sách thành công",
    correlation_id: Optional[str] = None,
) -> dict:
    """Tạo response danh sách có phân trang chuẩn hóa."""
    total_pages = math.ceil(total_items / page_size) if page_size > 0 and total_items > 0 else 0
    return {
        "success": True,
        "message": message,
        "data": {
            "items": items,
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total_items": total_items,
                "total_pages": total_pages,
            },
        },
        "correlation_id": correlation_id,
    }


def error_response(
    message: str,
    code: str = "INTERNAL_ERROR",
    details: Optional[dict[str, Any]] = None,
    correlation_id: Optional[str] = None,
) -> dict:
    """Tạo response lỗi chuẩn hóa theo Envelope API Contract."""
    return {
        "success": False,
        "message": message,
        "error": {
            "code": code,
            "details": details,
        },
        "correlation_id": correlation_id,
    }


def health_response(service_name: str, version: str = "0.1.0") -> dict:
    """Tạo response kiểm tra trạng thái dịch vụ."""
    return {
        "service": service_name,
        "status": "running",
        "version": version,
    }
