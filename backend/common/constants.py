"""
constants.py – Hằng số dùng chung cho toàn bộ hệ thống MiniERP.

Trách nhiệm:
    - Định nghĩa các hằng số được sử dụng lại ở nhiều module.
    - Đảm bảo tránh magic string/number rải rác trong codebase.
    - Chuẩn hóa các trạng thái nghiệp vụ và mã lỗi chuẩn theo Enum.
"""

from enum import Enum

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

# Tên file cơ sở dữ liệu mặc định
SALES_DB_NAME = "sales.db"
STOCK_DB_NAME = "stock.db"
INVOICE_DB_NAME = "invoice.db"
PAYMENT_DB_NAME = "payment.db"
INTEGRATION_DB_NAME = "integration.db"

# Trạng thái HTTP cơ bản
HTTP_200_OK = 200
HTTP_201_CREATED = 201
HTTP_400_BAD_REQUEST = 400
HTTP_404_NOT_FOUND = 404
HTTP_409_CONFLICT = 409
HTTP_422_UNPROCESSABLE_ENTITY = 422
HTTP_500_INTERNAL_SERVER_ERROR = 500
HTTP_502_BAD_GATEWAY = 502
HTTP_503_SERVICE_UNAVAILABLE = 503
HTTP_504_GATEWAY_TIMEOUT = 504

# Trạng thái dịch vụ
STATUS_RUNNING = "running"
STATUS_DEGRADED = "degraded"
STATUS_DOWN = "down"

# Timeout mặc định (giây) cho HTTP client
DEFAULT_REQUEST_TIMEOUT = 10

# Ngưỡng tồn kho thấp mặc định (có thể cấu hình)
LOW_STOCK_THRESHOLD = 5


# =============================================================================
# ENUM TRẠNG THÁI NGHIỆP VỤ (Chuẩn hóa toàn hệ thống)
# =============================================================================

class OrderStatus(str, Enum):
    """Trạng thái đơn hàng (Sales Service)."""
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    CONFIRMED = "CONFIRMED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class StockMovementType(str, Enum):
    """Loại biến động kho (Inventory Service)."""
    IMPORT = "IMPORT"
    EXPORT = "EXPORT"
    RESTORE = "RESTORE"
    ADJUSTMENT = "ADJUSTMENT"


class InvoicePaymentStatus(str, Enum):
    """Trạng thái thanh toán của hóa đơn (Invoice Service)."""
    UNPAID = "UNPAID"
    PAID = "PAID"


class InvoiceStatus(str, Enum):
    """Trạng thái hiệu lực hóa đơn (Invoice Service)."""
    ACTIVE = "ACTIVE"
    CANCELLED = "CANCELLED"


class PaymentMethod(str, Enum):
    """Phương thức thanh toán giả lập (Payment Service)."""
    CASH = "CASH"
    BANK_TRANSFER = "BANK_TRANSFER"


class PaymentStatus(str, Enum):
    """Trạng thái giao dịch thanh toán (Payment Service)."""
    PENDING = "PENDING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"


class IntegrationLogStatus(str, Enum):
    """Trạng thái nhật ký tích hợp (Integration Service)."""
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    TIMEOUT = "TIMEOUT"


class WorkflowStatus(str, Enum):
    """Trạng thái điều phối workflow (Integration Service)."""
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    COMPENSATING = "COMPENSATING"
    COMPENSATED = "COMPENSATED"


# =============================================================================
# ENUM MÃ LỖI NGHIỆP VỤ (Chuẩn hóa toàn hệ thống)
# =============================================================================

class ErrorCode(str, Enum):
    """Mã lỗi nghiệp vụ chuẩn hóa cho toàn hệ thống MiniERP."""
    VALIDATION_ERROR = "VALIDATION_ERROR"
    CUSTOMER_NOT_FOUND = "CUSTOMER_NOT_FOUND"
    CUSTOMER_INACTIVE = "CUSTOMER_INACTIVE"
    PRODUCT_NOT_FOUND = "PRODUCT_NOT_FOUND"
    PRODUCT_INACTIVE = "PRODUCT_INACTIVE"
    INVALID_QUANTITY = "INVALID_QUANTITY"
    INSUFFICIENT_STOCK = "INSUFFICIENT_STOCK"
    ORDER_NOT_FOUND = "ORDER_NOT_FOUND"
    INVALID_ORDER_STATUS = "INVALID_ORDER_STATUS"
    INVOICE_NOT_FOUND = "INVOICE_NOT_FOUND"
    INVOICE_ALREADY_PAID = "INVOICE_ALREADY_PAID"
    INVOICE_CANCELLED = "INVOICE_CANCELLED"
    PAYMENT_AMOUNT_MISMATCH = "PAYMENT_AMOUNT_MISMATCH"
    DUPLICATE_TRANSACTION = "DUPLICATE_TRANSACTION"
    IDEMPOTENCY_CONFLICT = "IDEMPOTENCY_CONFLICT"
    SERVICE_UNAVAILABLE = "SERVICE_UNAVAILABLE"
    SERVICE_TIMEOUT = "SERVICE_TIMEOUT"
    WORKFLOW_IN_PROGRESS = "WORKFLOW_IN_PROGRESS"
    WORKFLOW_FAILED = "WORKFLOW_FAILED"
    INTERNAL_ERROR = "INTERNAL_ERROR"
    # Bổ sung cho Inventory Service (NV05)
    DUPLICATE_SKU = "DUPLICATE_SKU"
    OPERATION_NOT_FOUND = "OPERATION_NOT_FOUND"
    INVALID_RESTORE_REQUEST = "INVALID_RESTORE_REQUEST"
    # Bổ sung cho Payment Service (NV07)
    PAYMENT_NOT_FOUND = "PAYMENT_NOT_FOUND"
