"""
api_client.py – HTTP API Client dùng httpx.AsyncClient giao tiếp giữa Integration Service và 4 phân hệ.

Trách nhiệm:
    - Quản lý vòng đời AsyncClient (connection pooling) gắn với FastAPI Lifespan.
    - Gửi HTTP request kèm X-Correlation-ID và đo duration_ms.
    - Tự động ghi nhật ký tích hợp qua integration_logger.
    - Ánh xạ lỗi mạng, timeout (504), unavailable (503), bad gateway (502) và lỗi nghiệp vụ.
"""

import time
from typing import Any, Optional
import httpx

from backend.common.constants import IntegrationLogStatus
from backend.common.exceptions import (
    BadGatewayException,
    MiniERPBaseException,
    ServiceTimeoutException,
    ServiceUnavailableException,
)

from .config import settings
from .integration_logger import log_http_call


class ServiceClientManager:
    """Quản lý httpx.AsyncClient dùng chung cho toàn bộ Integration Service."""

    def __init__(self) -> None:
        self._client: Optional[httpx.AsyncClient] = None

    async def startup(self) -> None:
        """Khởi tạo AsyncClient với connection pooling và timeout chuẩn."""
        if self._client is None or self._client.is_closed:
            timeout = httpx.Timeout(
                connect=5.0,
                read=float(settings.request_timeout),
                write=float(settings.request_timeout),
                pool=5.0,
            )
            limits = httpx.Limits(max_connections=50, max_keepalive_connections=20)
            self._client = httpx.AsyncClient(timeout=timeout, limits=limits)

    async def shutdown(self) -> None:
        """Đóng AsyncClient khi ứng dụng dừng."""
        if self._client is not None and not self._client.is_closed:
            await self._client.aclose()
            self._client = None

    def get_client(self) -> httpx.AsyncClient:
        """Lấy client hiện tại (tạo mới nếu chưa khởi tạo trong môi trường test)."""
        if self._client is None or self._client.is_closed:
            timeout = httpx.Timeout(float(settings.request_timeout))
            self._client = httpx.AsyncClient(timeout=timeout)
        return self._client


client_manager = ServiceClientManager()


SERVICE_BASE_URLS = {
    "sales_service": lambda: settings.sales_service_url,
    "inventory_service": lambda: settings.inventory_service_url,
    "invoice_service": lambda: settings.invoice_service_url,
    "payment_service": lambda: settings.payment_service_url,
}


async def call_service(
    target_service: str,
    method: str,
    endpoint: str,
    operation: str,
    correlation_id: str,
    json_body: Optional[dict[str, Any]] = None,
    params: Optional[dict[str, Any]] = None,
    extra_headers: Optional[dict[str, str]] = None,
    order_id: Optional[str] = None,
    invoice_id: Optional[str] = None,
    log_enabled: bool = True,
) -> dict[str, Any]:
    """
    Thực hiện cuộc gọi HTTP tới một phân hệ nội bộ và trả về dict JSON đã parse.
    Ném ngoại lệ chuẩn hóa nếu gặp timeout, mất kết nối hoặc lỗi nghiệp vụ.
    """
    base_url = SERVICE_BASE_URLS[target_service]().rstrip("/")
    url = f"{base_url}{endpoint}"
    headers = {"X-Correlation-ID": correlation_id}
    if extra_headers:
        headers.update(extra_headers)

    # Loại bỏ các query param có giá trị None
    clean_params = {k: v for k, v in (params or {}).items() if v is not None}

    client = client_manager.get_client()
    start_ts = time.perf_counter()

    try:
        resp = await client.request(
            method=method.upper(),
            url=url,
            json=json_body,
            params=clean_params or None,
            headers=headers,
        )
    except httpx.TimeoutException as exc:
        duration_ms = int((time.perf_counter() - start_ts) * 1000)
        if log_enabled:
            log_http_call(
                correlation_id=correlation_id,
                target_service=target_service,
                operation=operation,
                http_method=method.upper(),
                endpoint=endpoint,
                status=IntegrationLogStatus.TIMEOUT.value,
                order_id=order_id,
                invoice_id=invoice_id,
                request_payload=json_body,
                duration_ms=duration_ms,
                error_message=str(exc),
            )
        raise ServiceTimeoutException(target_service) from exc
    except httpx.RequestError as exc:
        duration_ms = int((time.perf_counter() - start_ts) * 1000)
        if log_enabled:
            log_http_call(
                correlation_id=correlation_id,
                target_service=target_service,
                operation=operation,
                http_method=method.upper(),
                endpoint=endpoint,
                status=IntegrationLogStatus.FAILED.value,
                order_id=order_id,
                invoice_id=invoice_id,
                request_payload=json_body,
                duration_ms=duration_ms,
                error_message=str(exc),
            )
        raise ServiceUnavailableException(target_service) from exc

    duration_ms = int((time.perf_counter() - start_ts) * 1000)

    try:
        body = resp.json()
    except ValueError as exc:
        if log_enabled:
            log_http_call(
                correlation_id=correlation_id,
                target_service=target_service,
                operation=operation,
                http_method=method.upper(),
                endpoint=endpoint,
                status=IntegrationLogStatus.FAILED.value,
                order_id=order_id,
                invoice_id=invoice_id,
                request_payload=json_body,
                http_status=resp.status_code,
                duration_ms=duration_ms,
                error_message="Response không phải JSON hợp lệ",
            )
        raise BadGatewayException(target_service, "Phản hồi không phải JSON hợp lệ") from exc

    if not isinstance(body, dict):
        raise BadGatewayException(target_service, "Cấu trúc JSON phản hồi không hợp lệ")

    if resp.status_code >= 400 or body.get("success") is False:
        err_obj = body.get("error") or {}
        err_code = err_obj.get("code", "INTERNAL_ERROR")
        err_msg = body.get("message", f"Lỗi từ {target_service}")
        err_details = err_obj.get("details")

        if log_enabled:
            log_http_call(
                correlation_id=correlation_id,
                target_service=target_service,
                operation=operation,
                http_method=method.upper(),
                endpoint=endpoint,
                status=IntegrationLogStatus.FAILED.value,
                order_id=order_id,
                invoice_id=invoice_id,
                request_payload=json_body,
                response_payload=body,
                http_status=resp.status_code,
                duration_ms=duration_ms,
                error_message=f"{err_code}: {err_msg}",
            )

        raise MiniERPBaseException(
            message=err_msg,
            code=resp.status_code if resp.status_code >= 400 else 400,
            error_code=err_code,
            details=err_details,
        )

    if log_enabled:
        log_http_call(
            correlation_id=correlation_id,
            target_service=target_service,
            operation=operation,
            http_method=method.upper(),
            endpoint=endpoint,
            status=IntegrationLogStatus.SUCCESS.value,
            order_id=order_id,
            invoice_id=invoice_id,
            request_payload=json_body,
            response_payload=body,
            http_status=resp.status_code,
            duration_ms=duration_ms,
        )

    return body
