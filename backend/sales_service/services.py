"""
services.py – Tầng xử lý nghiệp vụ (Business Logic Layer) cho Sales Service.

Trách nhiệm:
    - Quản lý nghiệp vụ khách hàng (tìm kiếm, phân trang, tạo mới, cập nhật).
    - Quản lý nghiệp vụ đơn hàng (kiểm tra khách hàng, tính tổng tiền, transaction nguyên tử).
    - Kiểm soát sơ đồ chuyển trạng thái đơn hàng hợp lệ.
    - Chống tạo đơn hàng trùng lặp (Idempotency) dựa trên khóa chính và đối chiếu nội dung.
"""

import sqlite3
import uuid
from pathlib import Path
from typing import Any, Optional

from backend.common.constants import ErrorCode, OrderStatus
from backend.common.database_utils import get_db_connection, transaction
from backend.common.exceptions import (
    BusinessRuleException,
    CustomerInactiveException,
    CustomerNotFoundException,
    IdempotencyConflictException,
    InvalidOrderStatusException,
    OrderNotFoundException,
    ValidationException,
)
from backend.common.utils import utc_now_iso

from .config import settings
from .repositories import CustomerRepository, OrderRepository
from .schemas import (
    CustomerCreate,
    CustomerUpdate,
    InternalOrderCreate,
    OrderStatusUpdate,
    SQLITE_MAX_INT,
)

# Ma trận chuyển đổi trạng thái đơn hàng hợp lệ (theo docs/status_transitions.md)
ALLOWED_ORDER_TRANSITIONS: dict[str, set[str]] = {
    OrderStatus.PENDING.value: {
        OrderStatus.PROCESSING.value,
        OrderStatus.CANCELLED.value,
    },
    OrderStatus.PROCESSING.value: {
        OrderStatus.CONFIRMED.value,
        OrderStatus.REJECTED.value,
        OrderStatus.FAILED.value,
    },
    OrderStatus.CONFIRMED.value: {
        OrderStatus.COMPLETED.value,
        OrderStatus.CANCELLED.value,
    },
    OrderStatus.REJECTED.value: set(),
    OrderStatus.CANCELLED.value: set(),
    OrderStatus.COMPLETED.value: set(),
    OrderStatus.FAILED.value: set(),
}


def _resolve_db_path(db_path: Optional[Path | str]) -> Path:
    return Path(db_path) if db_path else settings.database_path


# =============================================================================
# CUSTOMER SERVICES
# =============================================================================

def list_customers(
    page: int = 1,
    page_size: int = 20,
    search: Optional[str] = None,
    is_active: Optional[int] = None,
    db_path: Optional[Path | str] = None,
) -> tuple[list[dict[str, Any]], int]:
    """Lấy danh sách khách hàng có phân trang và lọc."""
    target_db = _resolve_db_path(db_path)
    with get_db_connection(target_db) as conn:
        return CustomerRepository.list_customers(
            conn=conn,
            page=page,
            page_size=page_size,
            search=search,
            is_active=is_active,
        )


def get_customer(customer_id: str, db_path: Optional[Path | str] = None) -> dict[str, Any]:
    """Lấy thông tin chi tiết một khách hàng."""
    target_db = _resolve_db_path(db_path)
    with get_db_connection(target_db) as conn:
        customer = CustomerRepository.get_by_id(conn, customer_id)
        if not customer:
            raise CustomerNotFoundException(customer_id)
        return customer


def create_customer(
    payload: CustomerCreate,
    db_path: Optional[Path | str] = None,
) -> dict[str, Any]:
    """Tạo khách hàng mới với mã định danh duy nhất an toàn khi đồng thời."""
    target_db = _resolve_db_path(db_path)
    customer_id = f"KH-{uuid.uuid4().hex[:8].upper()}"
    now = utc_now_iso()

    with get_db_connection(target_db) as conn:
        with transaction(conn):
            return CustomerRepository.create(
                conn=conn,
                customer_id=customer_id,
                name=payload.name,
                phone=payload.phone,
                email=payload.email,
                address=payload.address,
                created_at=now,
                updated_at=now,
            )


def update_customer(
    customer_id: str,
    payload: CustomerUpdate,
    db_path: Optional[Path | str] = None,
) -> dict[str, Any]:
    """Cập nhật thông tin khách hàng, phân biệt trường không gửi với trường gửi NULL."""
    target_db = _resolve_db_path(db_path)
    updates = payload.model_dump(exclude_unset=True)
    now = utc_now_iso()

    with get_db_connection(target_db) as conn:
        with transaction(conn):
            existing = CustomerRepository.get_by_id(conn, customer_id)
            if not existing:
                raise CustomerNotFoundException(customer_id)

            if not updates:
                return existing

            updated = CustomerRepository.update(
                conn=conn,
                customer_id=customer_id,
                updates=updates,
                updated_at=now,
            )
            return updated  # type: ignore[return-value]


# =============================================================================
# ORDER SERVICES
# =============================================================================

def _validate_no_duplicate_products(items: list[Any]) -> None:
    """Từ chối đơn hàng có mã product_id trùng lặp giữa các dòng."""
    seen: set[str] = set()
    duplicates: list[str] = []
    for item in items:
        if item.product_id in seen:
            duplicates.append(item.product_id)
        seen.add(item.product_id)
    if duplicates:
        raise BusinessRuleException(
            message="Danh sách sản phẩm không được chứa mã sản phẩm trùng lặp.",
            error_code=ErrorCode.VALIDATION_ERROR.value,
            details={"duplicate_product_ids": list(dict.fromkeys(duplicates))},
        )


def _compute_order_totals(items: list[Any]) -> tuple[list[dict[str, Any]], int]:
    """Tính toán thành tiền từng dòng và tổng giá trị đơn hàng bằng số nguyên VNĐ."""
    computed_items: list[dict[str, Any]] = []
    total_amount = 0

    for item in items:
        subtotal = item.quantity * item.unit_price
        if subtotal > SQLITE_MAX_INT:
            raise ValidationException(
                detail="Thành tiền của sản phẩm vượt quá giới hạn lưu trữ số nguyên của hệ thống.",
                details={"product_id": item.product_id},
            )
        total_amount += subtotal
        if total_amount > SQLITE_MAX_INT:
            raise ValidationException(
                detail="Tổng giá trị đơn hàng vượt quá giới hạn lưu trữ số nguyên của hệ thống.",
            )
        computed_items.append(
            {
                "product_id": item.product_id,
                "product_name": item.product_name,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "subtotal": subtotal,
            }
        )

    return computed_items, total_amount


def _is_same_order_content(existing: dict[str, Any], payload: InternalOrderCreate) -> bool:
    """Đối chiếu toàn bộ nội dung nghiệp vụ giữa đơn hàng đã lưu và request gửi lại."""
    if existing["customer_id"] != payload.customer_id:
        return False
    if (existing.get("note") or None) != (payload.note or None):
        return False

    existing_items = existing.get("items", [])
    if len(existing_items) != len(payload.items):
        return False

    for ex_item, req_item in zip(existing_items, payload.items):
        if (
            ex_item["product_id"] != req_item.product_id
            or ex_item["product_name"] != req_item.product_name
            or ex_item["quantity"] != req_item.quantity
            or ex_item["unit_price"] != req_item.unit_price
        ):
            return False

    return True


def create_order(
    payload: InternalOrderCreate,
    idempotency_key: Optional[str] = None,
    db_path: Optional[Path | str] = None,
) -> tuple[dict[str, Any], bool]:
    """
    Tạo đơn hàng mới trong một transaction nguyên tử.

    Returns:
        (order_dict, is_newly_created):
            - is_newly_created = True nếu vừa tạo mới trong DB.
            - is_newly_created = False nếu là request gửi lại giống hệt (Idempotent replay).
    """
    _validate_no_duplicate_products(payload.items)
    computed_items, total_amount = _compute_order_totals(payload.items)

    effective_order_id = (
        payload.order_id
        or (idempotency_key.strip() if idempotency_key and idempotency_key.strip() else None)
        or f"ORD-{uuid.uuid4().hex[:8].upper()}"
    )

    target_db = _resolve_db_path(db_path)
    now = utc_now_iso()

    with get_db_connection(target_db) as conn:
        # Bước 1: Kiểm tra khách hàng tồn tại và đang hoạt động
        customer = CustomerRepository.get_by_id(conn, payload.customer_id)
        if not customer:
            raise CustomerNotFoundException(payload.customer_id)
        if customer["is_active"] != 1:
            raise CustomerInactiveException(payload.customer_id)

        # Bước 2: Lưu đơn hàng và chi tiết trong cùng 1 transaction nguyên tử
        try:
            with transaction(conn):
                OrderRepository.insert_order(
                    conn=conn,
                    order_id=effective_order_id,
                    customer_id=payload.customer_id,
                    total_amount=total_amount,
                    status=OrderStatus.PENDING.value,
                    note=payload.note,
                    created_at=now,
                    updated_at=now,
                )
                for item in computed_items:
                    OrderRepository.insert_order_item(
                        conn=conn,
                        order_id=effective_order_id,
                        product_id=item["product_id"],
                        product_name=item["product_name"],
                        quantity=item["quantity"],
                        unit_price=item["unit_price"],
                        subtotal=item["subtotal"],
                        created_at=now,
                    )
        except sqlite3.IntegrityError:
            # Xử lý an toàn khi order_id bị trùng (kể cả khi 2 request chạy đồng thời)
            existing = OrderRepository.get_by_id(conn, effective_order_id)
            if existing is not None:
                if _is_same_order_content(existing, payload):
                    return existing, False
                raise IdempotencyConflictException(
                    detail=f"Mã đơn hàng '{effective_order_id}' đã tồn tại với nội dung khác.",
                    details={"order_id": effective_order_id},
                )
            raise

        created_order = OrderRepository.get_by_id(conn, effective_order_id)
        return created_order, True  # type: ignore[return-value]


def list_orders(
    page: int = 1,
    page_size: int = 20,
    order_id: Optional[str] = None,
    customer_id: Optional[str] = None,
    status: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    db_path: Optional[Path | str] = None,
) -> tuple[list[dict[str, Any]], int]:
    """Lấy danh sách đơn hàng có phân trang và bộ lọc."""
    target_db = _resolve_db_path(db_path)
    with get_db_connection(target_db) as conn:
        return OrderRepository.list_orders(
            conn=conn,
            page=page,
            page_size=page_size,
            order_id=order_id,
            customer_id=customer_id,
            status=status,
            from_date=from_date,
            to_date=to_date,
        )


def get_order(order_id: str, db_path: Optional[Path | str] = None) -> dict[str, Any]:
    """Lấy chi tiết đơn hàng theo order_id."""
    target_db = _resolve_db_path(db_path)
    with get_db_connection(target_db) as conn:
        order = OrderRepository.get_by_id(conn, order_id)
        if not order:
            raise OrderNotFoundException(order_id)
        return order


def update_order_status(
    order_id: str,
    payload: OrderStatusUpdate,
    db_path: Optional[Path | str] = None,
) -> dict[str, Any]:
    """
    Cập nhật trạng thái đơn hàng theo sơ đồ chuyển trạng thái hợp lệ.
    Sử dụng cập nhật có điều kiện theo trạng thái hiện tại để tránh race condition.
    """
    target_db = _resolve_db_path(db_path)
    target_status = payload.status.value
    now = utc_now_iso()

    with get_db_connection(target_db) as conn:
        with transaction(conn):
            existing = OrderRepository.get_by_id(conn, order_id)
            if not existing:
                raise OrderNotFoundException(order_id)

            current_status = existing["status"]
            allowed_targets = ALLOWED_ORDER_TRANSITIONS.get(current_status, set())

            if target_status not in allowed_targets:
                raise InvalidOrderStatusException(
                    order_id=order_id,
                    current_status=current_status,
                    target_status=target_status,
                )

            updated = OrderRepository.update_status_conditional(
                conn=conn,
                order_id=order_id,
                expected_current_status=current_status,
                new_status=target_status,
                note=payload.note,
                updated_at=now,
            )
            if not updated:
                raise InvalidOrderStatusException(
                    order_id=order_id,
                    current_status=current_status,
                    target_status=target_status,
                )

            return OrderRepository.get_by_id(conn, order_id)  # type: ignore[return-value]


def get_sales_summary(
    recent_limit: int = 5,
    db_path: Optional[Path | str] = None,
) -> dict[str, Any]:
    """Lấy số liệu thống kê tổng quan của Sales Service."""
    target_db = _resolve_db_path(db_path)
    with get_db_connection(target_db) as conn:
        return OrderRepository.get_sales_summary(conn, recent_limit=recent_limit)
