"""
constants.py – Hằng số dùng chung cho toàn bộ hệ thống MiniERP.

Trách nhiệm:
    - Định nghĩa các hằng số được sử dụng lại ở nhiều module.
    - Đảm bảo tránh magic string/number rải rác trong codebase.
"""

# Phiên bản hệ thống
APP_VERSION = "0.1.0"

# Tên các dịch vụ
SERVICE_NAMES = {
    "sales": "sales_service",
    "inventory": "inventory_service",
    "invoice": "invoice_service",
    "payment": "payment_service",
    "integration": "integration_service",
}

# Trạng thái HTTP cơ bản
HTTP_200_OK = 200
HTTP_201_CREATED = 201
HTTP_400_BAD_REQUEST = 400
HTTP_404_NOT_FOUND = 404
HTTP_409_CONFLICT = 409
HTTP_422_UNPROCESSABLE_ENTITY = 422
HTTP_500_INTERNAL_SERVER_ERROR = 500

# Trạng thái dịch vụ
STATUS_RUNNING = "running"
STATUS_DEGRADED = "degraded"
STATUS_DOWN = "down"

# Timeout mặc định (giây) cho HTTP client
DEFAULT_REQUEST_TIMEOUT = 10
