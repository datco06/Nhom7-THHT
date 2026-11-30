"""
services.py – Tầng xử lý nghiệp vụ (Business Logic Layer) cho Invoice Service.

Trách nhiệm:
    - Tạo hóa đơn từ đơn hàng (chống trùng order_id bằng UNIQUE + Idempotency).
    - Tra cứu hóa đơn theo invoice_id, order_id và danh sách phân trang.
    - Cập nhật trạng thái thanh toán (UNPAID -> PAID) an toàn, ghi nhận paid_at.
    - Hủy hóa đơn (chỉ cho phép khi đang ACTIVE và UNPAID).
"""

import sqlite3
import uuid
from pathlib import Path
from typing import Any, Optional

from backend.common.constants import InvoicePaymentStatus
from backend.common.database_utils import get_db_connection, immediate_transaction
from backend.common.exceptions import (
    IdempotencyConflictException,
    InvoiceAlreadyPaidException,
    InvoiceCancelledException,
    InvoiceNotFoundException,
    PaymentAmountMismatchException,
)
from backend.common.utils import utc_now_iso

from .config import settings
from .repositories import InvoiceRepository
from .schemas import (
    InvoiceCancelRequest,
    InvoiceCreate,
    InvoicePaymentStatusUpdate,
)


def _resolve_db_path(db_path: Optional[Path | str]) -> Path:
    return Path(db_path) if db_path else settings.database_path


def create_invoice(
    payload: InvoiceCreate,
    db_path: Optional[Path | str] = None,
) -> tuple[dict[str, Any], bool]:
    """
    Tạo hóa đơn mới từ đơn hàng trong transaction BEGIN IMMEDIATE.
    - Mỗi order_id chỉ có tối đa 1 hóa đơn (UNIQUE constraint).
    - Nếu gửi lại cùng order_id, customer_id, total_amount -> trả hóa đơn cũ (Idempotent replay).
    - Nếu cùng order_id nhưng khác nội dung -> raise IdempotencyConflictException (409).
    """
    target_db = _resolve_db_path(db_path)
    invoice_id = f"INV-{uuid.uuid4().hex[:8].upper()}"
    now = utc_now_iso()

    with get_db_connection(target_db) as conn:
        try:
            with immediate_transaction(conn):
                created = InvoiceRepository.insert_invoice(
                    conn=conn,
                    data={
                        "invoice_id": invoice_id,
                        "order_id": payload.order_id,
                        "customer_id": payload.customer_id,
                        "total_amount": payload.total_amount,
                        "issued_at": now,
                        "created_at": now,
                        "updated_at": now,
                    },
                )
                return created, True
        except sqlite3.IntegrityError:
            existing = InvoiceRepository.get_by_order_id(conn, payload.order_id)
            if existing is not None:
                if (
                    existing["customer_id"] == payload.customer_id
                    and existing["total_amount"] == payload.total_amount
                ):
                    return existing, False
                raise IdempotencyConflictException(
                    detail=f"Đơn hàng '{payload.order_id}' đã có hóa đơn với thông tin khác.",
                    details={"order_id": payload.order_id, "existing_invoice_id": existing["invoice_id"]},
                )
            raise


def get_invoice(invoice_id: str, db_path: Optional[Path | str] = None) -> dict[str, Any]:
    """Tra cứu hóa đơn theo invoice_id."""
    target_db = _resolve_db_path(db_path)
    with get_db_connection(target_db) as conn:
        invoice = InvoiceRepository.get_by_id(conn, invoice_id)
        if not invoice:
            raise InvoiceNotFoundException(invoice_id)
        return invoice


def get_invoice_by_order_id(order_id: str, db_path: Optional[Path | str] = None) -> dict[str, Any]:
    """Tra cứu hóa đơn theo order_id."""
    target_db = _resolve_db_path(db_path)
    with get_db_connection(target_db) as conn:
        invoice = InvoiceRepository.get_by_order_id(conn, order_id)
        if not invoice:
            raise InvoiceNotFoundException(order_id)
        return invoice


def list_invoices(
    page: int = 1,
    page_size: int = 20,
    invoice_id: Optional[str] = None,
    order_id: Optional[str] = None,
    customer_id: Optional[str] = None,
    payment_status: Optional[str] = None,
    invoice_status: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    db_path: Optional[Path | str] = None,
) -> tuple[list[dict[str, Any]], int]:
    """Lấy danh sách hóa đơn có phân trang và lọc đa tiêu chí."""
    target_db = _resolve_db_path(db_path)
    with get_db_connection(target_db) as conn:
        return InvoiceRepository.list_invoices(
            conn=conn,
            page=page,
            page_size=page_size,
            invoice_id=invoice_id,
            order_id=order_id,
            customer_id=customer_id,
            payment_status=payment_status,
            invoice_status=invoice_status,
            from_date=from_date,
            to_date=to_date,
        )


def update_payment_status(
    invoice_id: str,
    payload: InvoicePaymentStatusUpdate,
    db_path: Optional[Path | str] = None,
) -> tuple[dict[str, Any], bool]:
    """
    Cập nhật trạng thái thanh toán của hóa đơn (UNPAID -> PAID).
    - Hóa đơn đã CANCELLED không thể chuyển sang PAID.
    - Không cho phép chuyển PAID ngược về UNPAID.
    - Nếu đã PAID trước đó và gửi lại yêu cầu PAID -> trả về hóa đơn hiện tại (không ghi đè paid_at).
    """
    target_db = _resolve_db_path(db_path)
    now = utc_now_iso()

    with get_db_connection(target_db) as conn:
        with immediate_transaction(conn):
            existing = InvoiceRepository.get_by_id(conn, invoice_id)
            if not existing:
                raise InvoiceNotFoundException(invoice_id)

            if existing["invoice_status"] == "CANCELLED":
                raise InvoiceCancelledException(invoice_id)

            if payload.payment_status == InvoicePaymentStatus.UNPAID:
                if existing["payment_status"] == "PAID":
                    raise InvoiceAlreadyPaidException(invoice_id)
                return existing, False

            # Kiểm tra khớp số tiền nếu caller có truyền amount
            if payload.amount is not None and payload.amount != existing["total_amount"]:
                raise PaymentAmountMismatchException(
                    invoice_id=invoice_id,
                    expected_amount=existing["total_amount"],
                    received_amount=payload.amount,
                )

            if existing["payment_status"] == "PAID":
                # Idempotent replay: giữ nguyên paid_at ban đầu, không ghi đè
                return existing, False

            paid_at = payload.paid_at or now
            updated = InvoiceRepository.mark_as_paid_conditional(
                conn=conn,
                invoice_id=invoice_id,
                paid_at=paid_at,
                updated_at=now,
            )
            if not updated:
                raise InvoiceAlreadyPaidException(invoice_id)

            return InvoiceRepository.get_by_id(conn, invoice_id), True  # type: ignore[return-value]


def cancel_invoice(
    invoice_id: str,
    payload: Optional[InvoiceCancelRequest] = None,
    db_path: Optional[Path | str] = None,
) -> tuple[dict[str, Any], bool]:
    """
    Hủy hóa đơn (chỉ cho phép khi đang ACTIVE và UNPAID).
    Không cho phép hủy hóa đơn đã PAID.
    """
    target_db = _resolve_db_path(db_path)
    now = utc_now_iso()

    with get_db_connection(target_db) as conn:
        with immediate_transaction(conn):
            existing = InvoiceRepository.get_by_id(conn, invoice_id)
            if not existing:
                raise InvoiceNotFoundException(invoice_id)

            if existing["payment_status"] == "PAID":
                raise InvoiceAlreadyPaidException(invoice_id)

            if existing["invoice_status"] == "CANCELLED":
                return existing, False

            InvoiceRepository.cancel_invoice_conditional(
                conn=conn,
                invoice_id=invoice_id,
                updated_at=now,
            )
            return InvoiceRepository.get_by_id(conn, invoice_id), True  # type: ignore[return-value]


def get_invoice_summary(db_path: Optional[Path | str] = None) -> dict[str, Any]:
    """Lấy số liệu thống kê tổng quan hóa đơn."""
    target_db = _resolve_db_path(db_path)
    with get_db_connection(target_db) as conn:
        return InvoiceRepository.get_invoice_summary(conn)
