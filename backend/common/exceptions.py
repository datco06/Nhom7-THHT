"""
exceptions.py – Định nghĩa các exception tùy chỉnh cho hệ thống MiniERP.

Trách nhiệm:
    - Cung cấp các lớp ngoại lệ có ngữ nghĩa rõ ràng.
    - Hỗ trợ xử lý lỗi nhất quán giữa các phân hệ.
    - Được sử dụng bởi services.py và routes.py của từng phân hệ.

Lưu ý:
    - Chưa triển khai handler trong giai đoạn này.
    - Sẽ được tích hợp vào FastAPI exception handler ở nhiệm vụ tiếp theo.
"""


class MiniERPBaseException(Exception):
    """Ngoại lệ cơ sở của hệ thống MiniERP."""

    def __init__(self, message: str, code: int = 500):
        self.message = message
        self.code = code
        super().__init__(message)


class ResourceNotFoundException(MiniERPBaseException):
    """Tài nguyên không tồn tại (tương đương HTTP 404)."""

    def __init__(self, resource: str, resource_id: int | str):
        super().__init__(
            message=f"{resource} với id={resource_id} không tồn tại.",
            code=404,
        )


class ValidationException(MiniERPBaseException):
    """Dữ liệu đầu vào không hợp lệ (tương đương HTTP 422)."""

    def __init__(self, detail: str):
        super().__init__(message=detail, code=422)


class ConflictException(MiniERPBaseException):
    """Xung đột dữ liệu, ví dụ: trùng mã sản phẩm (tương đương HTTP 409)."""

    def __init__(self, detail: str):
        super().__init__(message=detail, code=409)


class ServiceUnavailableException(MiniERPBaseException):
    """Phân hệ liên kết không phản hồi (tương đương HTTP 503)."""

    def __init__(self, service_name: str):
        super().__init__(
            message=f"Dịch vụ '{service_name}' hiện không khả dụng.",
            code=503,
        )


class InsufficientStockException(MiniERPBaseException):
    """Số lượng tồn kho không đủ để thực hiện giao dịch."""

    def __init__(self, product_id: int | str, requested: int, available: int):
        super().__init__(
            message=(
                f"Sản phẩm id={product_id}: yêu cầu {requested} "
                f"nhưng chỉ còn {available} trong kho."
            ),
            code=400,
        )
