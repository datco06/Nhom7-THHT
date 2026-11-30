"""
test_payment_service.py – Kiểm thử tầng Services, Repositories, Idempotency,
Doanh thu và 4 Kịch bản Đồng thời bắt buộc cho Payment Service.
"""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pytest
from pydantic import ValidationError

from backend.common.constants import PaymentMethod, PaymentStatus
from backend.common.database_utils import get_db_connection, transaction
from backend.common.exceptions import (
    IdempotencyConflictException,
    InvoiceAlreadyPaidException,
    InvoiceCancelledException,
    PaymentAmountMismatchException,
    PaymentNotFoundException,
)
from backend.payment_service.database import init_db
from backend.payment_service import services
from backend.payment_service.schemas import PaymentConfirmRequest, SQLITE_MAX_INT


@pytest.fixture
def payment_db(tmp_path: Path) -> Path:
    """Tạo payment.db tạm thời cho mỗi test case."""
    db_file = tmp_path / "payment.db"
    init_db(db_file)
    return db_file


# =============================================================================
# 1. KIỂM THỬ XÁC NHẬN THANH TOÁN & VALIDATION
# =============================================================================

def test_confirm_payment_cash_and_bank_transfer(payment_db: Path):
    p1, new1 = services.confirm_payment(
        PaymentConfirmRequest(
            invoice_id="INV001",
            order_id="ORD001",
            transaction_code="TXN-CASH-001",
            amount=750000,
            expected_amount=750000,
            payment_method=PaymentMethod.CASH,
        ),
        db_path=payment_db,
    )
    assert new1 is True
    assert p1["payment_id"].startswith("PAY-")
    assert p1["status"] == PaymentStatus.SUCCESS.value
    assert p1["confirmed_at"] is not None

    p2, new2 = services.confirm_payment(
        PaymentConfirmRequest(
            invoice_id="INV002",
            order_id="ORD002",
            transaction_code="TXN-BANK-002",
            amount=1200000,
            expected_amount=1200000,
            payment_method=PaymentMethod.BANK_TRANSFER,
        ),
        db_path=payment_db,
    )
    assert new2 is True
    assert p2["payment_method"] == "BANK_TRANSFER"


def test_confirm_payment_validation_and_business_errors(payment_db: Path):
    with pytest.raises(ValidationError):
        PaymentConfirmRequest(invoice_id="  ", transaction_code="T1", amount=100, payment_method=PaymentMethod.CASH)
    with pytest.raises(ValidationError):
        PaymentConfirmRequest(invoice_id="INV1", transaction_code="", amount=100, payment_method=PaymentMethod.CASH)
    with pytest.raises(ValidationError):
        PaymentConfirmRequest(invoice_id="INV1", transaction_code="T1", amount=0, payment_method=PaymentMethod.CASH)
    with pytest.raises(ValidationError):
        PaymentConfirmRequest(invoice_id="INV1", transaction_code="T1", amount=-50, payment_method=PaymentMethod.CASH)
    with pytest.raises(ValidationError):
        PaymentConfirmRequest(invoice_id="INV1", transaction_code="T1", amount=100.5, payment_method=PaymentMethod.CASH)  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        PaymentConfirmRequest(invoice_id="INV1", transaction_code="T1", amount=SQLITE_MAX_INT + 1, payment_method=PaymentMethod.CASH)
    with pytest.raises(ValidationError):
        PaymentConfirmRequest(invoice_id="INV1", transaction_code="T1", amount=100, payment_method="CREDIT_CARD")  # type: ignore[arg-type]

    # Thiếu tiền & Thừa tiền
    with pytest.raises(PaymentAmountMismatchException):
        services.confirm_payment(
            PaymentConfirmRequest(
                invoice_id="INV001",
                transaction_code="TXN-LOW",
                amount=500000,
                expected_amount=750000,
                payment_method=PaymentMethod.CASH,
            ),
            db_path=payment_db,
        )

    with pytest.raises(PaymentAmountMismatchException):
        services.confirm_payment(
            PaymentConfirmRequest(
                invoice_id="INV001",
                transaction_code="TXN-HIGH",
                amount=900000,
                expected_amount=750000,
                payment_method=PaymentMethod.CASH,
            ),
            db_path=payment_db,
        )

    # Hóa đơn đã hủy
    with pytest.raises(InvoiceCancelledException):
        services.confirm_payment(
            PaymentConfirmRequest(
                invoice_id="INV-CANC",
                transaction_code="TXN-CANC",
                amount=500000,
                invoice_status="CANCELLED",
                payment_method=PaymentMethod.CASH,
            ),
            db_path=payment_db,
        )


# =============================================================================
# 2. KIỂM THỬ CHỐNG THANH TOÁN TRÙNG (IDEMPOTENCY)
# =============================================================================

def test_payment_idempotency_and_duplicate_invoice_guard(payment_db: Path):
    req = PaymentConfirmRequest(
        invoice_id="INV001",
        order_id="ORD001",
        transaction_code="TXN001",
        amount=750000,
        payment_method=PaymentMethod.BANK_TRANSFER,
    )
    p1, new1 = services.confirm_payment(req, db_path=payment_db)
    assert new1 is True

    # Gửi lại cùng transaction_code và cùng nội dung -> trả bản ghi cũ, không đổi confirmed_at
    p2, new2 = services.confirm_payment(req, db_path=payment_db)
    assert new2 is False
    assert p2["payment_id"] == p1["payment_id"]
    assert p2["confirmed_at"] == p1["confirmed_at"]

    # Cùng transaction_code nhưng khác amount / invoice_id / payment_method -> IDEMPOTENCY_CONFLICT
    with pytest.raises(IdempotencyConflictException):
        services.confirm_payment(
            PaymentConfirmRequest(
                invoice_id="INV001",
                transaction_code="TXN001",
                amount=800000,
                payment_method=PaymentMethod.BANK_TRANSFER,
            ),
            db_path=payment_db,
        )

    # Khác transaction_code (TXN002) nhưng cùng invoice_id (INV001) đã SUCCESS -> INVOICE_ALREADY_PAID
    with pytest.raises(InvoiceAlreadyPaidException):
        services.confirm_payment(
            PaymentConfirmRequest(
                invoice_id="INV001",
                transaction_code="TXN002",
                amount=750000,
                payment_method=PaymentMethod.CASH,
            ),
            db_path=payment_db,
        )

    with get_db_connection(payment_db) as conn:
        assert conn.execute("SELECT COUNT(*) FROM payments;").fetchone()[0] == 1


# =============================================================================
# 3. KIỂM THỬ TRA CỨU & THỐNG KÊ DOANH THU
# =============================================================================

def test_lookup_and_revenue_summary(payment_db: Path):
    p1, _ = services.confirm_payment(
        PaymentConfirmRequest(
            invoice_id="INV-R1",
            transaction_code="TXN-R1",
            amount=500000,
            payment_method=PaymentMethod.CASH,
        ),
        db_path=payment_db,
    )
    # Chèn thêm 1 bản ghi FAILED và 1 PENDING để kiểm tra thống kê loại trừ chúng khỏi doanh thu
    with get_db_connection(payment_db) as conn:
        with transaction(conn):
            conn.execute(
                """
                INSERT INTO payments (payment_id, transaction_code, invoice_id, amount, payment_method, status, failure_reason, created_at, updated_at)
                VALUES ('PAY-FAIL', 'TXN-FAIL', 'INV-R2', 999000, 'CASH', 'FAILED', 'Test fail', '2026-11-30', '2026-11-30'),
                       ('PAY-PEND', 'TXN-PEND', 'INV-R3', 888000, 'BANK_TRANSFER', 'PENDING', NULL, '2026-11-30', '2026-11-30');
                """
            )

    assert services.get_payment(p1["payment_id"], db_path=payment_db)["transaction_code"] == "TXN-R1"
    assert services.get_payment_by_transaction_code("TXN-R1", db_path=payment_db)["payment_id"] == p1["payment_id"]
    assert services.get_success_payment_by_invoice("INV-R1", db_path=payment_db)["payment_id"] == p1["payment_id"]

    with pytest.raises(PaymentNotFoundException):
        services.get_payment("PAY-NOPE", db_path=payment_db)

    summary = services.get_payment_summary(db_path=payment_db)
    assert summary["total_transactions"] == 3
    assert summary["success_transactions"] == 1
    assert summary["failed_transactions"] == 1
    assert summary["pending_transactions"] == 1
    assert summary["total_success_amount"] == 500000
    assert summary["cash_amount"] == 500000
    assert summary["bank_transfer_amount"] == 0


# =============================================================================
# 4. KIỂM THỬ 4 KỊCH BẢN ĐỒNG THỜI (BẮT BUỘC MỤC 22)
# =============================================================================

def test_concurrency_scenario_1_same_transaction_code(payment_db: Path):
    """Kịch bản 1: Hai request đồng thời cùng transaction_code -> chỉ 1 bản ghi SUCCESS."""
    req = PaymentConfirmRequest(
        invoice_id="INV-C1",
        transaction_code="TXN-C1",
        amount=750000,
        payment_method=PaymentMethod.BANK_TRANSFER,
    )

    def worker(_):
        return services.confirm_payment(req, db_path=payment_db)

    with ThreadPoolExecutor(max_workers=2) as ex:
        results = list(ex.map(worker, [1, 2]))

    assert [r[1] for r in results].count(True) == 1
    assert [r[1] for r in results].count(False) == 1
    assert results[0][0]["payment_id"] == results[1][0]["payment_id"]
    assert services.get_payment_summary(db_path=payment_db)["total_success_amount"] == 750000


def test_concurrency_scenario_2_different_txn_same_invoice(payment_db: Path):
    """Kịch bản 2: Hai mã giao dịch khác nhau cùng thanh toán 1 hóa đơn -> chỉ 1 SUCCESS."""
    def worker(txn: str):
        try:
            services.confirm_payment(
                PaymentConfirmRequest(
                    invoice_id="INV-C2",
                    transaction_code=txn,
                    amount=750000,
                    payment_method=PaymentMethod.CASH,
                ),
                db_path=payment_db,
            )
            return "SUCCESS"
        except InvoiceAlreadyPaidException:
            return "ALREADY_PAID"

    with ThreadPoolExecutor(max_workers=2) as ex:
        results = list(ex.map(worker, ["TXN-A", "TXN-B"]))

    assert results.count("SUCCESS") == 1
    assert results.count("ALREADY_PAID") == 1


def test_concurrency_scenario_3_same_txn_different_content(payment_db: Path):
    """Kịch bản 3: Hai request cạnh tranh cùng transaction_code nhưng khác số tiền -> 1 OK, 1 Conflict."""
    def worker(amt: int):
        try:
            services.confirm_payment(
                PaymentConfirmRequest(
                    invoice_id="INV-C3",
                    transaction_code="TXN-C3",
                    amount=amt,
                    payment_method=PaymentMethod.CASH,
                ),
                db_path=payment_db,
            )
            return "OK"
        except IdempotencyConflictException:
            return "CONFLICT"

    with ThreadPoolExecutor(max_workers=2) as ex:
        results = list(ex.map(worker, [500000, 900000]))

    assert results.count("OK") == 1
    assert results.count("CONFLICT") == 1
