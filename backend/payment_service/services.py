"""
services.py – Tầng xử lý nghiệp vụ (Business Logic Layer) cho Payment Service.

Trách nhiệm:
    - Tiếp nhận và xác nhận thanh toán giả lập (CASH, BANK_TRANSFER).
    - Chống thanh toán trùng bằng BEGIN IMMEDIATE + UNIQUE(transaction_code)
      + Unique Partial Index uq_payments_invoice_success.
    - Tra cứu giao dịch theo payment_id, transaction_code, invoice_id (SUCCESS).
    - Thống kê doanh thu thực thu mô phỏng từ các giao dịch SUCCESS.
"""

import sqlite3
import uuid
from pathlib import Path
from typing import Any, Optional

from backend.common.constants import PaymentStatus
from backend.common.database_utils import get_db_connection, immediate_transaction
from backend.common.exceptions import (
    IdempotencyConflictException,
    InvoiceAlreadyPaidException,
    InvoiceCancelledException,
    PaymentAmountMismatchException,
    PaymentNotFoundException,
)
from backend.common.utils import utc_now_iso

from .config import settings
from .repositories import PaymentRepository
from .schemas import PaymentConfirmRequest


def _resolve_db_path(db_path: Optional[Path | str]) -> Path:
    return Path(db_path) if db_path else settings.database_path


def _is_same_payment_content(existing: dict[str, Any], payload: PaymentConfirmRequest) -> bool:
    """Đối chiếu toàn bộ nội dung bất biến giữa giao dịch đã lưu và request gửi lại."""
    if existing["invoice_id"] != payload.invoice_id:
        return False
    if existing["amount"] != payload.amount:
        return False
    if existing["payment_method"] != payload.payment_method.value:
        return False
    if payload.order_id is not None and existing.get("order_id") != payload.order_id:
        return False
    return True


def confirm_payment(
    payload: PaymentConfirmRequest,
    db_path: Optional[Path | str] = None,
) -> tuple[dict[str, Any], bool]:
    """
    Xác nhận thanh toán giả lập trong transaction BEGIN IMMEDIATE.

    Returns:
        (payment_dict, is_newly_created):
            - is_newly_created = True nếu vừa ghi nhận giao dịch SUCCESS mới.
            - is_newly_created = False nếu là retry cùng transaction_code và cùng nội dung.
    """
    target_db = _resolve_db_path(db_path)
    now = utc_now_iso()
    payment_id = f"PAY-{uuid.uuid4().hex[:8].upper()}"

    with get_db_connection(target_db) as conn:
        try:
            with immediate_transaction(conn):
                # 1. Kiểm tra transaction_code đã tồn tại chưa (Idempotency)
                existing_by_txn = PaymentRepository.get_by_transaction_code(conn, payload.transaction_code)
                if existing_by_txn is not None:
                    if _is_same_payment_content(existing_by_txn, payload):
                        return existing_by_txn, False
                    raise IdempotencyConflictException(
                        detail=f"Mã giao dịch '{payload.transaction_code}' đã được sử dụng cho nội dung khác.",
                        details={
                            "transaction_code": payload.transaction_code,
                            "existing_payment_id": existing_by_txn["payment_id"],
                        },
                    )

                # 2. Kiểm tra trạng thái hóa đơn nếu Integration Service truyền sang
                if payload.invoice_status == "CANCELLED":
                    raise InvoiceCancelledException(payload.invoice_id)

                # 3. Kiểm tra khớp số tiền nếu Integration Service truyền expected_amount
                if payload.expected_amount is not None and payload.amount != payload.expected_amount:
                    raise PaymentAmountMismatchException(
                        invoice_id=payload.invoice_id,
                        expected_amount=payload.expected_amount,
                        received_amount=payload.amount,
                    )

                # 4. Kiểm tra hóa đơn đã có giao dịch SUCCESS khác chưa
                existing_success = PaymentRepository.get_success_by_invoice_id(conn, payload.invoice_id)
                if existing_success is not None:
                    raise InvoiceAlreadyPaidException(payload.invoice_id)

                # 5. Ghi nhận giao dịch SUCCESS
                created = PaymentRepository.insert_payment(
                    conn=conn,
                    data={
                        "payment_id": payment_id,
                        "transaction_code": payload.transaction_code,
                        "invoice_id": payload.invoice_id,
                        "order_id": payload.order_id,
                        "amount": payload.amount,
                        "payment_method": payload.payment_method.value,
                        "status": PaymentStatus.SUCCESS.value,
                        "failure_reason": None,
                        "confirmed_at": now,
                        "created_at": now,
                        "updated_at": now,
                    },
                )
                return created, True
        except sqlite3.IntegrityError as exc:
            # Lớp bảo vệ cuối cùng ở tầng DB nếu có race condition
            err_msg = str(exc).lower()
            existing_by_txn = PaymentRepository.get_by_transaction_code(conn, payload.transaction_code)
            if existing_by_txn is not None:
                if _is_same_payment_content(existing_by_txn, payload):
                    return existing_by_txn, False
                raise IdempotencyConflictException(
                    detail=f"Mã giao dịch '{payload.transaction_code}' đã được sử dụng cho nội dung khác.",
                    details={"transaction_code": payload.transaction_code},
                )
            if "invoice_id" in err_msg or "uq_payments_invoice_success" in err_msg:
                raise InvoiceAlreadyPaidException(payload.invoice_id)
            raise


def get_payment(payment_id: str, db_path: Optional[Path | str] = None) -> dict[str, Any]:
    """Tra cứu giao dịch theo payment_id."""
    target_db = _resolve_db_path(db_path)
    with get_db_connection(target_db) as conn:
        payment = PaymentRepository.get_by_id(conn, payment_id)
        if not payment:
            raise PaymentNotFoundException(payment_id)
        return payment


def get_payment_by_transaction_code(
    transaction_code: str,
    db_path: Optional[Path | str] = None,
) -> dict[str, Any]:
    """Tra cứu giao dịch theo transaction_code."""
    target_db = _resolve_db_path(db_path)
    with get_db_connection(target_db) as conn:
        payment = PaymentRepository.get_by_transaction_code(conn, transaction_code)
        if not payment:
            raise PaymentNotFoundException(transaction_code)
        return payment


def get_success_payment_by_invoice(
    invoice_id: str,
    db_path: Optional[Path | str] = None,
) -> dict[str, Any]:
    """Tra cứu giao dịch SUCCESS của một hóa đơn."""
    target_db = _resolve_db_path(db_path)
    with get_db_connection(target_db) as conn:
        payment = PaymentRepository.get_success_by_invoice_id(conn, invoice_id)
        if not payment:
            raise PaymentNotFoundException(invoice_id)
        return payment


def list_payments(
    page: int = 1,
    page_size: int = 20,
    payment_id: Optional[str] = None,
    transaction_code: Optional[str] = None,
    invoice_id: Optional[str] = None,
    order_id: Optional[str] = None,
    payment_method: Optional[str] = None,
    status: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    db_path: Optional[Path | str] = None,
) -> tuple[list[dict[str, Any]], int]:
    """Lấy danh sách giao dịch thanh toán có phân trang và bộ lọc."""
    target_db = _resolve_db_path(db_path)
    with get_db_connection(target_db) as conn:
        return PaymentRepository.list_payments(
            conn=conn,
            page=page,
            page_size=page_size,
            payment_id=payment_id,
            transaction_code=transaction_code,
            invoice_id=invoice_id,
            order_id=order_id,
            payment_method=payment_method,
            status=status,
            from_date=from_date,
            to_date=to_date,
        )


def get_payment_summary(
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    db_path: Optional[Path | str] = None,
) -> dict[str, Any]:
    """Lấy số liệu thống kê giao dịch và doanh thu thực thu (chỉ tính SUCCESS)."""
    target_db = _resolve_db_path(db_path)
    with get_db_connection(target_db) as conn:
        return PaymentRepository.get_payment_summary(conn, from_date=from_date, to_date=to_date)
