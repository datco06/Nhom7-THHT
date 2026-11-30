"""
responses.py – Chuẩn hóa cấu trúc response trả về từ các API.

Trách nhiệm:
    - Định nghĩa hàm tiện ích tạo response JSON nhất quán.
    - Đảm bảo tất cả API trả về cùng một định dạng envelope.
    - Được sử dụng bởi routes.py của từng phân hệ.

Cấu trúc response thống nhất:
    {
        "success": bool,
        "message": str,
        "data": any | null
    }

Lưu ý:
    - Chưa tích hợp vào routes nghiệp vụ; sẽ áp dụng ở nhiệm vụ tiếp theo.
"""

from typing import Any


def success_response(data: Any = None, message: str = "Thành công") -> dict:
    """Tạo response thành công chuẩn hóa."""
    return {
        "success": True,
        "message": message,
        "data": data,
    }


def error_response(message: str, data: Any = None) -> dict:
    """Tạo response lỗi chuẩn hóa."""
    return {
        "success": False,
        "message": message,
        "data": data,
    }


def health_response(service_name: str, version: str = "0.1.0") -> dict:
    """Tạo response kiểm tra trạng thái dịch vụ."""
    return {
        "service": service_name,
        "status": "running",
        "version": version,
    }
