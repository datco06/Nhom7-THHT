"""
services.py – Tầng xử lý nghiệp vụ (Business Logic Layer) cho Inventory Service.

Trách nhiệm:
    - Quản lý danh mục sản phẩm (tìm kiếm, phân trang, tạo mới, cập nhật).
    - Kiểm tra khả năng đáp ứng tồn kho (gộp dòng trùng, không làm thay đổi dữ liệu).
    - Nhập kho, xuất kho nguyên tử, hoàn kho (Saga Compensation).
    - Chống bán vượt tồn kho và chống xử lý lặp lại bằng BEGIN IMMEDIATE + operation_id.
"""

import uuid
from pathlib import Path
from typing import Any, Optional

from backend.common.constants import (
    ErrorCode,
    LOW_STOCK_THRESHOLD,
    StockMovementType,
)
from backend.common.database_utils import get_db_connection, immediate_transaction
from backend.common.exceptions import (
    BusinessRuleException,
    DuplicateSkuException,
    IdempotencyConflictException,
    InsufficientStockException,
    OperationNotFoundException,
    ProductInactiveException,
    ProductNotFoundException,
    ValidationException,
)
from backend.common.utils import utc_now_iso

from .config import settings
from .repositories import ProductRepository, StockMovementRepository
from .schemas import (
    ProductCreate,
    ProductUpdate,
    SQLITE_MAX_INT,
    StockCheckRequest,
    StockExportRequest,
    StockImportRequest,
    StockRestoreRequest,
)


def _resolve_db_path(db_path: Optional[Path | str]) -> Path:
    return Path(db_path) if db_path else settings.database_path


def _compute_stock_status(stock_quantity: int, threshold: int = LOW_STOCK_THRESHOLD) -> str:
    """Tính trạng thái tồn kho hiển thị từ số lượng thực tế."""
    if stock_quantity <= 0:
        return "OUT_OF_STOCK"
    if stock_quantity <= threshold:
        return "LOW_STOCK"
    return "IN_STOCK"


def _enrich_product(product: dict[str, Any]) -> dict[str, Any]:
    """Bổ sung trường stock_status tính động vào thông tin sản phẩm."""
    enriched = dict(product)
    enriched["stock_status"] = _compute_stock_status(enriched["stock_quantity"])
    return enriched


def _validate_no_duplicate_product_ids(items: list[Any]) -> None:
    """Từ chối danh sách có mã product_id trùng lặp trong thao tác ghi kho."""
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


def _build_operation_response(
    operation_id: str,
    movements: list[dict[str, Any]],
) -> dict[str, Any]:
    """Chuẩn hóa kết quả trả về cho một thao tác kho."""
    first = movements[0]
    return {
        "operation_id": operation_id,
        "movement_type": first["movement_type"],
        "order_id": first.get("order_id"),
        "movements": movements,
    }


def _verify_idempotent_match(
    existing_movements: list[dict[str, Any]],
    expected_type: str,
    expected_order_id: Optional[str],
    expected_items: list[tuple[str, int]],
) -> bool:
    """
    Đối chiếu toàn bộ nội dung thao tác đã lưu trong stock_movements với request gửi lại.
    """
    if len(existing_movements) != len(expected_items):
        return False

    for mv, (req_pid, req_qty) in zip(existing_movements, expected_items):
        if (
            mv["movement_type"] != expected_type
            or (mv.get("order_id") or None) != (expected_order_id or None)
            or mv["product_id"] != req_pid
            or mv["quantity"] != req_qty
        ):
            return False
    return True


# =============================================================================
# PRODUCT SERVICES
# =============================================================================

def list_products(
    page: int = 1,
    page_size: int = 20,
    search: Optional[str] = None,
    category: Optional[str] = None,
    is_active: Optional[int] = None,
    stock_status: Optional[str] = None,
    db_path: Optional[Path | str] = None,
) -> tuple[list[dict[str, Any]], int]:
    """Lấy danh sách sản phẩm có phân trang, tìm kiếm và lọc."""
    target_db = _resolve_db_path(db_path)
    with get_db_connection(target_db) as conn:
        items, total_items = ProductRepository.list_products(
            conn=conn,
            page=page,
            page_size=page_size,
            search=search,
            category=category,
            is_active=is_active,
            stock_status=stock_status,
            low_stock_threshold=LOW_STOCK_THRESHOLD,
        )
        return [_enrich_product(item) for item in items], total_items


def get_product(product_id: str, db_path: Optional[Path | str] = None) -> dict[str, Any]:
    """Tra cứu chi tiết sản phẩm theo product_id."""
    target_db = _resolve_db_path(db_path)
    with get_db_connection(target_db) as conn:
        product = ProductRepository.get_by_id(conn, product_id)
        if not product:
            raise ProductNotFoundException(product_id)
        return _enrich_product(product)


def create_product(
    payload: ProductCreate,
    db_path: Optional[Path | str] = None,
) -> dict[str, Any]:
    """
    Tạo sản phẩm mới. Nếu stock_quantity > 0 (nhập tồn đầu kỳ),
    tự động tạo bản ghi stock_movements loại IMPORT trong cùng transaction.
    """
    target_db = _resolve_db_path(db_path)
    product_id = f"SP-{uuid.uuid4().hex[:8].upper()}"
    now = utc_now_iso()

    with get_db_connection(target_db) as conn:
        with immediate_transaction(conn):
            if ProductRepository.get_by_sku(conn, payload.sku):
                raise DuplicateSkuException(payload.sku)

            product = ProductRepository.create(
                conn=conn,
                data={
                    "product_id": product_id,
                    "sku": payload.sku,
                    "name": payload.name,
                    "category": payload.category,
                    "description": payload.description,
                    "price": payload.price,
                    "stock_quantity": payload.stock_quantity,
                    "unit": payload.unit,
                    "image_url": payload.image_url,
                    "created_at": now,
                    "updated_at": now,
                },
            )

            if payload.stock_quantity > 0:
                StockMovementRepository.insert_movement(
                    conn=conn,
                    data={
                        "movement_id": f"MOV-{uuid.uuid4().hex[:10].upper()}",
                        "operation_id": f"INIT-{product_id}",
                        "product_id": product_id,
                        "order_id": None,
                        "movement_type": StockMovementType.IMPORT.value,
                        "quantity": payload.stock_quantity,
                        "stock_before": 0,
                        "stock_after": payload.stock_quantity,
                        "reason": "Khởi tạo tồn kho ban đầu khi tạo sản phẩm",
                        "created_at": now,
                    },
                )

            return _enrich_product(product)


def update_product(
    product_id: str,
    payload: ProductUpdate,
    db_path: Optional[Path | str] = None,
) -> dict[str, Any]:
    """Cập nhật thông tin sản phẩm (không cho phép sửa stock_quantity)."""
    target_db = _resolve_db_path(db_path)
    updates = payload.model_dump(exclude_unset=True)
    now = utc_now_iso()

    with get_db_connection(target_db) as conn:
        with immediate_transaction(conn):
            existing = ProductRepository.get_by_id(conn, product_id)
            if not existing:
                raise ProductNotFoundException(product_id)

            if not updates:
                return _enrich_product(existing)

            if "sku" in updates and updates["sku"] != existing["sku"]:
                sku_owner = ProductRepository.get_by_sku(conn, updates["sku"])
                if sku_owner and sku_owner["product_id"] != product_id:
                    raise DuplicateSkuException(updates["sku"])

            updated = ProductRepository.update(
                conn=conn,
                product_id=product_id,
                updates=updates,
                updated_at=now,
            )
            return _enrich_product(updated)  # type: ignore[arg-type]


# =============================================================================
# STOCK CHECK SERVICE (READ-ONLY)
# =============================================================================

def check_stock(
    payload: StockCheckRequest,
    db_path: Optional[Path | str] = None,
) -> dict[str, Any]:
    """
    Kiểm tra khả năng đáp ứng tồn kho cho danh sách sản phẩm.
    - Tự động gộp số lượng nếu có dòng trùng product_id.
    - Không làm thay đổi tồn kho hoặc ghi biến động.
    """
    aggregated: dict[str, int] = {}
    for item in payload.items:
        aggregated[item.product_id] = aggregated.get(item.product_id, 0) + item.quantity
        if aggregated[item.product_id] > SQLITE_MAX_INT:
            raise ValidationException("Tổng số lượng kiểm tra vượt quá giới hạn lưu trữ.")

    target_db = _resolve_db_path(db_path)
    results: list[dict[str, Any]] = []
    is_all_sufficient = True

    with get_db_connection(target_db) as conn:
        for pid, req_qty in aggregated.items():
            product = ProductRepository.get_by_id(conn, pid)
            if not product:
                raise ProductNotFoundException(pid)

            available = product["stock_quantity"]
            is_active = product["is_active"]
            is_ok = (is_active == 1) and (available >= req_qty)
            if not is_ok:
                is_all_sufficient = False

            results.append(
                {
                    "product_id": pid,
                    "product_name": product["name"],
                    "unit_price": product["price"],
                    "requested_quantity": req_qty,
                    "available_quantity": available,
                    "is_active": is_active,
                    "is_sufficient": is_ok,
                    "is_available": is_ok,
                }
            )

    return {
        "is_all_sufficient": is_all_sufficient,
        "results": results,
    }


# =============================================================================
# STOCK IMPORT, EXPORT, RESTORE (ATOMIC + IDEMPOTENT + BEGIN IMMEDIATE)
# =============================================================================

def import_stock(
    payload: StockImportRequest,
    db_path: Optional[Path | str] = None,
) -> tuple[dict[str, Any], bool]:
    """
    Nhập thêm hàng vào kho trong một transaction BEGIN IMMEDIATE.
    Returns: (StockOperationResponse dict, is_newly_executed)
    """
    target_db = _resolve_db_path(db_path)
    now = utc_now_iso()
    expected_items = [(payload.product_id, payload.quantity)]

    with get_db_connection(target_db) as conn:
        with immediate_transaction(conn):
            # 1. Kiểm tra Idempotency
            existing_mvs = StockMovementRepository.get_by_operation_id(conn, payload.operation_id)
            if existing_mvs:
                if _verify_idempotent_match(
                    existing_mvs,
                    StockMovementType.IMPORT.value,
                    None,
                    expected_items,
                ):
                    return _build_operation_response(payload.operation_id, existing_mvs), False
                raise IdempotencyConflictException(
                    detail=f"Mã thao tác '{payload.operation_id}' đã tồn tại với nội dung khác.",
                    details={"operation_id": payload.operation_id},
                )

            # 2. Kiểm tra sản phẩm tồn tại và hoạt động
            product = ProductRepository.get_by_id(conn, payload.product_id)
            if not product:
                raise ProductNotFoundException(payload.product_id)
            if product["is_active"] != 1:
                raise ProductInactiveException(payload.product_id)

            stock_before = product["stock_quantity"]
            stock_after = stock_before + payload.quantity
            if stock_after > SQLITE_MAX_INT:
                raise ValidationException(
                    detail="Số lượng tồn kho sau nhập vượt quá giới hạn lưu trữ số nguyên SQLite.",
                    details={"product_id": payload.product_id},
                )

            # 3. Cộng tồn kho & ghi stock_movements
            ProductRepository.add_stock_atomic(conn, payload.product_id, payload.quantity, now)
            mv_data = {
                "movement_id": f"MOV-{uuid.uuid4().hex[:10].upper()}",
                "operation_id": payload.operation_id,
                "product_id": payload.product_id,
                "order_id": None,
                "movement_type": StockMovementType.IMPORT.value,
                "quantity": payload.quantity,
                "stock_before": stock_before,
                "stock_after": stock_after,
                "reason": payload.reason or "Nhập hàng vào kho",
                "created_at": now,
            }
            StockMovementRepository.insert_movement(conn, mv_data)
            return _build_operation_response(payload.operation_id, [mv_data]), True


def export_stock(
    payload: StockExportRequest,
    db_path: Optional[Path | str] = None,
) -> tuple[dict[str, Any], bool]:
    """
    Xuất kho nguyên tử cho một hoặc nhiều sản phẩm trong 1 transaction BEGIN IMMEDIATE.
    - Chống bán vượt tồn kho bằng UPDATE có điều kiện (stock_quantity >= quantity).
    - Nếu bất kỳ sản phẩm nào không đủ tồn kho -> rollback toàn bộ, không trừ kho phần nào.
    """
    _validate_no_duplicate_product_ids(payload.items)
    target_db = _resolve_db_path(db_path)
    now = utc_now_iso()
    expected_items = [(item.product_id, item.quantity) for item in payload.items]

    with get_db_connection(target_db) as conn:
        with immediate_transaction(conn):
            # 1. Kiểm tra Idempotency
            existing_mvs = StockMovementRepository.get_by_operation_id(conn, payload.operation_id)
            if existing_mvs:
                if _verify_idempotent_match(
                    existing_mvs,
                    StockMovementType.EXPORT.value,
                    payload.order_id,
                    expected_items,
                ):
                    return _build_operation_response(payload.operation_id, existing_mvs), False
                raise IdempotencyConflictException(
                    detail=f"Mã thao tác '{payload.operation_id}' đã tồn tại với nội dung khác.",
                    details={"operation_id": payload.operation_id},
                )

            # 2. Kiểm tra điều kiện toàn bộ sản phẩm trước khi trừ
            products_map: dict[str, dict[str, Any]] = {}
            for item in payload.items:
                product = ProductRepository.get_by_id(conn, item.product_id)
                if not product:
                    raise ProductNotFoundException(item.product_id)
                if product["is_active"] != 1:
                    raise ProductInactiveException(item.product_id)
                if product["stock_quantity"] < item.quantity:
                    raise InsufficientStockException(
                        product_id=item.product_id,
                        requested=item.quantity,
                        available=product["stock_quantity"],
                    )
                products_map[item.product_id] = product

            # 3. Trừ kho nguyên tử và ghi stock_movements cho từng dòng
            created_movements: list[dict[str, Any]] = []
            total_items = len(payload.items)
            for idx, item in enumerate(payload.items):
                product = products_map[item.product_id]
                stock_before = product["stock_quantity"]
                stock_after = stock_before - item.quantity

                deducted = ProductRepository.deduct_stock_atomic(
                    conn=conn,
                    product_id=item.product_id,
                    quantity=item.quantity,
                    updated_at=now,
                )
                if not deducted:
                    raise InsufficientStockException(
                        product_id=item.product_id,
                        requested=item.quantity,
                        available=stock_before,
                    )

                item_op_id = (
                    payload.operation_id
                    if total_items == 1
                    else f"{payload.operation_id}::{idx}:{item.product_id}"
                )
                mv_data = {
                    "movement_id": f"MOV-{uuid.uuid4().hex[:10].upper()}",
                    "operation_id": item_op_id,
                    "product_id": item.product_id,
                    "order_id": payload.order_id,
                    "movement_type": StockMovementType.EXPORT.value,
                    "quantity": item.quantity,
                    "stock_before": stock_before,
                    "stock_after": stock_after,
                    "reason": payload.reason or (
                        f"Xuất kho theo đơn hàng {payload.order_id}" if payload.order_id else "Xuất kho"
                    ),
                    "created_at": now,
                }
                StockMovementRepository.insert_movement(conn, mv_data)
                created_movements.append(mv_data)

            return _build_operation_response(payload.operation_id, created_movements), True


def restore_stock(
    payload: StockRestoreRequest,
    db_path: Optional[Path | str] = None,
) -> tuple[dict[str, Any], bool]:
    """
    Hoàn kho (Saga Compensation) trong 1 transaction BEGIN IMMEDIATE.
    - Phải đối chiếu giao dịch EXPORT gốc của (order_id, product_id).
    - Chống hoàn kho vượt quá số lượng đã xuất hoặc hoàn kho hai lần.
    - Ghi mới bản ghi RESTORE, giữ nguyên lịch sử EXPORT ban đầu.
    """
    _validate_no_duplicate_product_ids(payload.items)
    target_db = _resolve_db_path(db_path)
    now = utc_now_iso()
    expected_items = [(item.product_id, item.quantity) for item in payload.items]

    with get_db_connection(target_db) as conn:
        with immediate_transaction(conn):
            # 1. Kiểm tra Idempotency cho chính operation_id hoàn kho
            existing_mvs = StockMovementRepository.get_by_operation_id(conn, payload.operation_id)
            if existing_mvs:
                if _verify_idempotent_match(
                    existing_mvs,
                    StockMovementType.RESTORE.value,
                    payload.order_id,
                    expected_items,
                ):
                    return _build_operation_response(payload.operation_id, existing_mvs), False
                raise IdempotencyConflictException(
                    detail=f"Mã thao tác hoàn kho '{payload.operation_id}' đã tồn tại với nội dung khác.",
                    details={"operation_id": payload.operation_id},
                )

            # 2. Kiểm tra điều kiện hoàn kho cho toàn bộ sản phẩm
            products_map: dict[str, dict[str, Any]] = {}
            for item in payload.items:
                product = ProductRepository.get_by_id(conn, item.product_id)
                if not product:
                    raise ProductNotFoundException(item.product_id)

                total_exported, total_restored = StockMovementRepository.get_exported_and_restored_qty(
                    conn=conn,
                    order_id=payload.order_id,
                    product_id=item.product_id,
                )
                if total_exported == 0:
                    raise BusinessRuleException(
                        message=(
                            f"Không tìm thấy giao dịch xuất kho thành công cho đơn hàng '{payload.order_id}' "
                            f"và sản phẩm '{item.product_id}'."
                        ),
                        error_code=ErrorCode.INVALID_RESTORE_REQUEST.value,
                        details={"order_id": payload.order_id, "product_id": item.product_id},
                    )
                if total_restored + item.quantity > total_exported:
                    raise BusinessRuleException(
                        message=(
                            f"Số lượng hoàn kho ({item.quantity}) vượt quá phần chưa hoàn còn lại "
                            f"của đơn hàng '{payload.order_id}'."
                        ),
                        error_code=ErrorCode.INVALID_RESTORE_REQUEST.value,
                        details={
                            "order_id": payload.order_id,
                            "product_id": item.product_id,
                            "total_exported": total_exported,
                            "already_restored": total_restored,
                            "requested_restore": item.quantity,
                        },
                    )
                if product["stock_quantity"] + item.quantity > SQLITE_MAX_INT:
                    raise ValidationException("Số lượng tồn kho sau hoàn vượt quá giới hạn lưu trữ.")

                products_map[item.product_id] = product

            # 3. Cộng lại tồn kho và ghi mới bản ghi RESTORE
            created_movements: list[dict[str, Any]] = []
            total_items = len(payload.items)
            for idx, item in enumerate(payload.items):
                product = products_map[item.product_id]
                stock_before = product["stock_quantity"]
                stock_after = stock_before + item.quantity

                ProductRepository.add_stock_atomic(conn, item.product_id, item.quantity, now)

                item_op_id = (
                    payload.operation_id
                    if total_items == 1
                    else f"{payload.operation_id}::{idx}:{item.product_id}"
                )
                mv_data = {
                    "movement_id": f"MOV-{uuid.uuid4().hex[:10].upper()}",
                    "operation_id": item_op_id,
                    "product_id": item.product_id,
                    "order_id": payload.order_id,
                    "movement_type": StockMovementType.RESTORE.value,
                    "quantity": item.quantity,
                    "stock_before": stock_before,
                    "stock_after": stock_after,
                    "reason": payload.reason or f"Hoàn kho bù trừ cho đơn hàng {payload.order_id}",
                    "created_at": now,
                }
                StockMovementRepository.insert_movement(conn, mv_data)
                created_movements.append(mv_data)

            return _build_operation_response(payload.operation_id, created_movements), True


# =============================================================================
# MOVEMENTS, OPERATION LOOKUP & SUMMARY
# =============================================================================

def get_operation(operation_id: str, db_path: Optional[Path | str] = None) -> dict[str, Any]:
    """Tra cứu kết quả thao tác kho đã thực hiện theo operation_id."""
    target_db = _resolve_db_path(db_path)
    with get_db_connection(target_db) as conn:
        mvs = StockMovementRepository.get_by_operation_id(conn, operation_id)
        if not mvs:
            raise OperationNotFoundException(operation_id)
        return _build_operation_response(operation_id, mvs)


def list_movements(
    page: int = 1,
    page_size: int = 20,
    product_id: Optional[str] = None,
    order_id: Optional[str] = None,
    operation_id: Optional[str] = None,
    movement_type: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    db_path: Optional[Path | str] = None,
) -> tuple[list[dict[str, Any]], int]:
    """Tra cứu lịch sử biến động kho có phân trang và lọc."""
    target_db = _resolve_db_path(db_path)
    with get_db_connection(target_db) as conn:
        return StockMovementRepository.list_movements(
            conn=conn,
            page=page,
            page_size=page_size,
            product_id=product_id,
            order_id=order_id,
            operation_id=operation_id,
            movement_type=movement_type,
            from_date=from_date,
            to_date=to_date,
        )


def get_inventory_summary(db_path: Optional[Path | str] = None) -> dict[str, Any]:
    """Lấy số liệu thống kê tổng quan Inventory Service phục vụ Dashboard."""
    target_db = _resolve_db_path(db_path)
    with get_db_connection(target_db) as conn:
        summary = ProductRepository.get_inventory_summary(conn, low_stock_threshold=LOW_STOCK_THRESHOLD)
        summary["low_stock_items"] = [_enrich_product(p) for p in summary["low_stock_items"]]
        return summary
