"""
exceptions.py – Định nghĩa các exception tùy chỉnh và FastAPI Exception Handlers.

Trách nhiệm:
    - Cung cấp các lớp ngoại lệ có ngữ nghĩa rõ ràng gắn với ErrorCode chuẩn hóa.
    - Đăng ký exception handler toàn cục cho FastAPI để mọi lỗi (bao gồm
      RequestValidationError và lỗi không mong muốn) đều trả về ErrorResponse thống nhất.
    - Không làm lộ stack trace hoặc câu lệnh SQL nhạy cảm ra client.
"""

import logging
from typing import Any, Optional
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .constants import ErrorCode

logger = logging.getLogger("minierp.exceptions")


class MiniERPBaseException(Exception):
    """Ngoại lệ cơ sở của hệ thống MiniERP."""

    def __init__(
        self,
        message: str,
        code: int = 500,
        error_code: str = ErrorCode.INTERNAL_ERROR.value,
        details: Optional[dict[str, Any]] = None,
    ):
        self.message = message
        self.code = code
        self.error_code = error_code
        self.details = details
        super().__init__(message)


class ResourceNotFoundException(MiniERPBaseException):
    """Tài nguyên không tồn tại (HTTP 404)."""

    def __init__(
        self,
        resource: str,
        resource_id: int | str,
        error_code: str = ErrorCode.INTERNAL_ERROR.value,
        details: Optional[dict[str, Any]] = None,
    ):
        super().__init__(
            message=f"{resource} với mã '{resource_id}' không tồn tại.",
            code=404,
            error_code=error_code,
            details=details or {"resource": resource, "id": str(resource_id)},
        )


class CustomerNotFoundException(MiniERPBaseException):
    """Khách hàng không tồn tại (HTTP 404)."""

    def __init__(self, customer_id: str):
        super().__init__(
            message=f"Không tìm thấy khách hàng với mã '{customer_id}'.",
            code=404,
            error_code=ErrorCode.CUSTOMER_NOT_FOUND.value,
            details={"customer_id": customer_id},
        )


class CustomerInactiveException(MiniERPBaseException):
    """Khách hàng đã ngừng hoạt động (HTTP 400)."""

    def __init__(self, customer_id: str):
        super().__init__(
            message=f"Khách hàng '{customer_id}' đã ngừng hoạt động.",
            code=400,
            error_code=ErrorCode.CUSTOMER_INACTIVE.value,
            details={"customer_id": customer_id},
        )


class OrderNotFoundException(MiniERPBaseException):
    """Đơn hàng không tồn tại (HTTP 404)."""

    def __init__(self, order_id: str):
        super().__init__(
            message=f"Không tìm thấy đơn hàng với mã '{order_id}'.",
            code=404,
            error_code=ErrorCode.ORDER_NOT_FOUND.value,
            details={"order_id": order_id},
        )


class InvalidOrderStatusException(MiniERPBaseException):
    """Chuyển đổi trạng thái đơn hàng không hợp lệ (HTTP 409)."""

    def __init__(self, order_id: str, current_status: str, target_status: str):
        super().__init__(
            message=(
                f"Không thể chuyển trạng thái đơn hàng '{order_id}' "
                f"từ '{current_status}' sang '{target_status}'."
            ),
            code=409,
            error_code=ErrorCode.INVALID_ORDER_STATUS.value,
            details={
                "order_id": order_id,
                "current_status": current_status,
                "target_status": target_status,
            },
        )


class ValidationException(MiniERPBaseException):
    """Dữ liệu đầu vào không hợp lệ về mặt nghiệp vụ (HTTP 422)."""

    def __init__(
        self,
        detail: str,
        error_code: str = ErrorCode.VALIDATION_ERROR.value,
        details: Optional[dict[str, Any]] = None,
        code: int = 422,
    ):
        super().__init__(
            message=detail,
            code=code,
            error_code=error_code,
            details=details,
        )


class BusinessRuleException(MiniERPBaseException):
    """Vi phạm quy tắc nghiệp vụ (HTTP 400)."""

    def __init__(
        self,
        message: str,
        error_code: str = ErrorCode.VALIDATION_ERROR.value,
        details: Optional[dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            code=400,
            error_code=error_code,
            details=details,
        )


class ConflictException(MiniERPBaseException):
    """Xung đột dữ liệu hoặc trạng thái (HTTP 409)."""

    def __init__(
        self,
        detail: str,
        error_code: str = ErrorCode.IDEMPOTENCY_CONFLICT.value,
        details: Optional[dict[str, Any]] = None,
    ):
        super().__init__(
            message=detail,
            code=409,
            error_code=error_code,
            details=details,
        )


class IdempotencyConflictException(ConflictException):
    """Xung đột khóa chống xử lý lặp khi nội dung yêu cầu khác nhau (HTTP 409)."""

    def __init__(self, detail: str, details: Optional[dict[str, Any]] = None):
        super().__init__(
            detail=detail,
            error_code=ErrorCode.IDEMPOTENCY_CONFLICT.value,
            details=details,
        )


class ServiceUnavailableException(MiniERPBaseException):
    """Phân hệ liên kết không phản hồi (HTTP 503)."""

    def __init__(self, service_name: str):
        super().__init__(
            message=f"Dịch vụ '{service_name}' hiện không khả dụng.",
            code=503,
            error_code=ErrorCode.SERVICE_UNAVAILABLE.value,
            details={"service": service_name},
        )


class InsufficientStockException(MiniERPBaseException):
    """Số lượng tồn kho không đủ để thực hiện giao dịch (HTTP 400)."""

    def __init__(self, product_id: int | str, requested: int, available: int):
        super().__init__(
            message=(
                f"Sản phẩm '{product_id}': yêu cầu {requested} "
                f"nhưng chỉ còn {available} trong kho."
            ),
            code=400,
            error_code=ErrorCode.INSUFFICIENT_STOCK.value,
            details={
                "product_id": str(product_id),
                "requested_quantity": requested,
                "available_quantity": available,
            },
        )


class ProductNotFoundException(MiniERPBaseException):
    """Sản phẩm không tồn tại (HTTP 404)."""

    def __init__(self, product_id: str):
        super().__init__(
            message=f"Không tìm thấy sản phẩm với mã '{product_id}'.",
            code=404,
            error_code=ErrorCode.PRODUCT_NOT_FOUND.value,
            details={"product_id": product_id},
        )


class ProductInactiveException(MiniERPBaseException):
    """Sản phẩm đã ngừng kinh doanh (HTTP 400)."""

    def __init__(self, product_id: str):
        super().__init__(
            message=f"Sản phẩm '{product_id}' đã ngừng kinh doanh.",
            code=400,
            error_code=ErrorCode.PRODUCT_INACTIVE.value,
            details={"product_id": product_id},
        )


class DuplicateSkuException(MiniERPBaseException):
    """Mã SKU sản phẩm đã tồn tại (HTTP 409)."""

    def __init__(self, sku: str):
        super().__init__(
            message=f"Mã SKU '{sku}' đã tồn tại trong hệ thống.",
            code=409,
            error_code=ErrorCode.DUPLICATE_SKU.value,
            details={"sku": sku},
        )


class OperationNotFoundException(MiniERPBaseException):
    """Không tìm thấy thao tác kho theo operation_id (HTTP 404)."""

    def __init__(self, operation_id: str):
        super().__init__(
            message=f"Không tìm thấy thao tác kho với mã '{operation_id}'.",
            code=404,
            error_code=ErrorCode.OPERATION_NOT_FOUND.value,
            details={"operation_id": operation_id},
        )


class InvoiceNotFoundException(MiniERPBaseException):
    """Hóa đơn không tồn tại (HTTP 404)."""

    def __init__(self, identifier: str):
        super().__init__(
            message=f"Không tìm thấy hóa đơn '{identifier}'.",
            code=404,
            error_code=ErrorCode.INVOICE_NOT_FOUND.value,
            details={"invoice_identifier": identifier},
        )


class InvoiceAlreadyPaidException(MiniERPBaseException):
    """Hóa đơn đã được thanh toán trước đó (HTTP 409)."""

    def __init__(self, invoice_id: str):
        super().__init__(
            message=f"Hóa đơn '{invoice_id}' đã được thanh toán hoàn tất.",
            code=409,
            error_code=ErrorCode.INVOICE_ALREADY_PAID.value,
            details={"invoice_id": invoice_id},
        )


class InvoiceCancelledException(MiniERPBaseException):
    """Hóa đơn đã bị hủy, không thể thực hiện thao tác (HTTP 409)."""

    def __init__(self, invoice_id: str):
        super().__init__(
            message=f"Hóa đơn '{invoice_id}' đã bị hủy.",
            code=409,
            error_code=ErrorCode.INVOICE_CANCELLED.value,
            details={"invoice_id": invoice_id},
        )


class PaymentAmountMismatchException(MiniERPBaseException):
    """Số tiền thanh toán không khớp với tổng tiền hóa đơn (HTTP 400)."""

    def __init__(self, invoice_id: str, expected_amount: int, received_amount: int):
        super().__init__(
            message=(
                f"Số tiền thanh toán ({received_amount:,} VNĐ) không khớp với "
                f"tổng tiền hóa đơn '{invoice_id}' ({expected_amount:,} VNĐ)."
            ),
            code=400,
            error_code=ErrorCode.PAYMENT_AMOUNT_MISMATCH.value,
            details={
                "invoice_id": invoice_id,
                "expected_amount": expected_amount,
                "received_amount": received_amount,
            },
        )


class PaymentNotFoundException(MiniERPBaseException):
    """Giao dịch thanh toán không tồn tại (HTTP 404)."""

    def __init__(self, identifier: str):
        super().__init__(
            message=f"Không tìm thấy giao dịch thanh toán '{identifier}'.",
            code=404,
            error_code=ErrorCode.PAYMENT_NOT_FOUND.value,
            details={"payment_identifier": identifier},
        )


class DuplicateTransactionException(MiniERPBaseException):
    """Mã giao dịch thanh toán đã tồn tại (HTTP 409)."""

    def __init__(self, transaction_code: str):
        super().__init__(
            message=f"Mã giao dịch '{transaction_code}' đã tồn tại trong hệ thống.",
            code=409,
            error_code=ErrorCode.DUPLICATE_TRANSACTION.value,
            details={"transaction_code": transaction_code},
        )


class ServiceTimeoutException(MiniERPBaseException):
    """Dịch vụ phụ thuộc phản hồi quá thời gian (HTTP 504)."""

    def __init__(self, service_name: str):
        super().__init__(
            message=f"Dịch vụ '{service_name}' phản hồi quá thời gian quy định.",
            code=504,
            error_code=ErrorCode.SERVICE_TIMEOUT.value,
            details={"service": service_name},
        )


class BadGatewayException(MiniERPBaseException):
    """Phản hồi không hợp lệ từ dịch vụ phụ thuộc (HTTP 502)."""

    def __init__(self, service_name: str, detail: str = "Phản hồi không hợp lệ"):
        super().__init__(
            message=f"Dịch vụ '{service_name}' trả về phản hồi không hợp lệ: {detail}",
            code=502,
            error_code=ErrorCode.INTERNAL_ERROR.value,
            details={"service": service_name, "detail": detail},
        )


class WorkflowInProgressException(MiniERPBaseException):
    """Workflow đang được xử lý bởi một request khác (HTTP 409)."""

    def __init__(self, identifier: str):
        super().__init__(
            message="Yêu cầu đang được xử lý, vui lòng chờ hoàn tất.",
            code=409,
            error_code=ErrorCode.WORKFLOW_IN_PROGRESS.value,
            details={"identifier": identifier},
        )


class WorkflowFailedException(MiniERPBaseException):
    """Quy trình tích hợp liên phân hệ thất bại (HTTP 500)."""

    def __init__(self, message: str, details: Optional[dict[str, Any]] = None):
        super().__init__(
            message=message,
            code=500,
            error_code=ErrorCode.WORKFLOW_FAILED.value,
            details=details,
        )


def _get_correlation_id(request: Request) -> Optional[str]:
    """Lấy correlation_id từ header request nếu có."""
    return request.headers.get("X-Correlation-ID") or request.headers.get("x-correlation-id")


def register_exception_handlers(app: FastAPI) -> None:
    """Đăng ký các handler chuẩn hóa ErrorResponse cho FastAPI application."""

    @app.exception_handler(MiniERPBaseException)
    async def minierp_exception_handler(request: Request, exc: MiniERPBaseException):
        correlation_id = _get_correlation_id(request)
        return JSONResponse(
            status_code=exc.code,
            content={
                "success": False,
                "message": exc.message,
                "error": {
                    "code": exc.error_code,
                    "details": exc.details,
                },
                "correlation_id": correlation_id,
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        correlation_id = _get_correlation_id(request)
        errors = []
        for err in exc.errors():
            loc = ".".join(str(x) for x in err.get("loc", []))
            errors.append({"field": loc, "issue": err.get("msg", "Không hợp lệ")})

        return JSONResponse(
            status_code=422,
            content={
                "success": False,
                "message": "Dữ liệu đầu vào không hợp lệ",
                "error": {
                    "code": ErrorCode.VALIDATION_ERROR.value,
                    "details": {"errors": errors},
                },
                "correlation_id": correlation_id,
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        correlation_id = _get_correlation_id(request)
        logger.exception("Unhandled exception occurred", exc_info=exc)
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "message": "Đã xảy ra lỗi xử lý nội bộ máy chủ.",
                "error": {
                    "code": ErrorCode.INTERNAL_ERROR.value,
                    "details": None,
                },
                "correlation_id": correlation_id,
            },
        )
