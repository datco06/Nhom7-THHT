"""
test_invoice_service.py – Kiểm thử tầng Services, Repositories, Transaction,
Trạng thái và 4 Kịch bản Đồng thời bắt buộc cho Invoice Service.
"""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pytest
from pydantic import ValidationError

from backend.common.constants import InvoicePaymentStatus, InvoiceStatus
from backend.common.database_utils import get_db_connection
from backend.common.exceptions import (
    IdempotencyConflictException,
    InvoiceAlreadyPaidException,
    InvoiceCancelledException,
    InvoiceNotFoundException,
    PaymentAmountMismatchException,
)
from backend.invoice_service.database import init_db
from backend.invoice_service import services
from backend.invoice_service.schemas import (
    InvoiceCreate,
    InvoicePaymentStatusUpdate,
    SQLITE_MAX_INT,
)


@pytest.fixture
def invoice_db(tmp_path: Path) -> Path:
    """Tạo invoice.db tạm thời cho mỗi test case."""
    db_file = tmp_path / "invoice.db"
    init_db(db_file)
    return db_file


# =============================================================================
# 1. KIỂM THỬ TẠO HÓA ĐƠN & CHỐNG TRÙNG LẶP
# =============================================================================

def test_create_invoice_valid_and_idempotent(invoice_db: Path):
    inv, is_new = services.create_invoice(
        InvoiceCreate(order_id="ORD001", customer_id="KH001", total_amount=750000),
        db_path=invoice_db,
    )
    assert is_new is True
    assert inv["invoice_id"].startswith("INV-")
    assert inv["invoice_status"] == InvoiceStatus.ACTIVE.value
    assert inv["payment_status"] == InvoicePaymentStatus.UNPAID.value
    assert inv["paid_at"] is None
    assert inv["total_amount"] == 750000

    # Gửi lại cùng request -> không tạo mới, trả hóa đơn cũ
    inv2, is_new2 = services.create_invoice(
        InvoiceCreate(order_id="ORD001", customer_id="KH001", total_amount=750000),
        db_path=invoice_db,
    )
    assert is_new2 is False
    assert inv2["invoice_id"] == inv["invoice_id"]

    # Cùng order_id nhưng khác total_amount -> IDEMPOTENCY_CONFLICT
    with pytest.raises(IdempotencyConflictException):
        services.create_invoice(
            InvoiceCreate(order_id="ORD001", customer_id="KH001", total_amount=999000),
            db_path=invoice_db,
        )


def test_create_invoice_validation_errors():
    with pytest.raises(ValidationError):
        InvoiceCreate(order_id="   ", customer_id="KH001", total_amount=1000)
    with pytest.raises(ValidationError):
        InvoiceCreate(order_id="ORD001", customer_id="", total_amount=1000)
    with pytest.raises(ValidationError):
        InvoiceCreate(order_id="ORD001", customer_id="KH001", total_amount=-100)
    with pytest.raises(ValidationError):
        InvoiceCreate(order_id="ORD001", customer_id="KH001", total_amount=SQLITE_MAX_INT + 1)


# =============================================================================
# 2. KIỂM THỬ TRẠNG THÁI THANH TOÁN & HỦY HÓA ĐƠN
# =============================================================================

def test_payment_status_transitions_and_cancel(invoice_db: Path):
    inv, _ = services.create_invoice(
        InvoiceCreate(order_id="ORD002", customer_id="KH001", total_amount=500000),
        db_path=invoice_db,
    )
    iid = inv["invoice_id"]

    # Sai số tiền -> PAYMENT_AMOUNT_MISMATCH
    with pytest.raises(PaymentAmountMismatchException):
        services.update_payment_status(
            iid,
            InvoicePaymentStatusUpdate(payment_status=InvoicePaymentStatus.PAID, amount=400000),
            db_path=invoice_db,
        )

    # Cập nhật UNPAID -> PAID
    paid_inv, updated = services.update_payment_status(
        iid,
        InvoicePaymentStatusUpdate(
            payment_status=InvoicePaymentStatus.PAID,
            paid_at="2026-11-30T10:15:00+00:00",
            amount=500000,
        ),
        db_path=invoice_db,
    )
    assert updated is True
    assert paid_inv["payment_status"] == "PAID"
    assert paid_inv["paid_at"] == "2026-11-30T10:15:00+00:00"

    # Thử lại cập nhật PAID -> không ghi đè paid_at
    paid_again, updated_again = services.update_payment_status(
        iid,
        InvoicePaymentStatusUpdate(
            payment_status=InvoicePaymentStatus.PAID,
            paid_at="2026-12-01T00:00:00+00:00",
        ),
        db_path=invoice_db,
    )
    assert updated_again is False
    assert paid_again["paid_at"] == "2026-11-30T10:15:00+00:00"

    # Không cho chuyển PAID về UNPAID
    with pytest.raises(InvoiceAlreadyPaidException):
        services.update_payment_status(
            iid,
            InvoicePaymentStatusUpdate(payment_status=InvoicePaymentStatus.UNPAID),
            db_path=invoice_db,
        )

    # Không cho hủy hóa đơn đã PAID
    with pytest.raises(InvoiceAlreadyPaidException):
        services.cancel_invoice(iid, db_path=invoice_db)

    # Hủy hóa đơn UNPAID và từ chối chuyển sang PAID sau khi hủy
    inv3, _ = services.create_invoice(
        InvoiceCreate(order_id="ORD003", customer_id="KH002", total_amount=200000),
        db_path=invoice_db,
    )
    cancelled, is_c = services.cancel_invoice(inv3["invoice_id"], db_path=invoice_db)
    assert is_c is True
    assert cancelled["invoice_status"] == "CANCELLED"

    with pytest.raises(InvoiceCancelledException):
        services.update_payment_status(
            inv3["invoice_id"],
            InvoicePaymentStatusUpdate(payment_status=InvoicePaymentStatus.PAID),
            db_path=invoice_db,
        )


# =============================================================================
# 3. KIỂM THỬ TRA CỨU & THỐNG KÊ
# =============================================================================

def test_lookup_pagination_and_summary(invoice_db: Path):
    inv1, _ = services.create_invoice(
        InvoiceCreate(order_id="ORD-L1", customer_id="KH001", total_amount=100000),
        db_path=invoice_db,
    )
    inv2, _ = services.create_invoice(
        InvoiceCreate(order_id="ORD-L2", customer_id="KH002", total_amount=200000),
        db_path=invoice_db,
    )
    services.update_payment_status(
        inv1["invoice_id"],
        InvoicePaymentStatusUpdate(payment_status=InvoicePaymentStatus.PAID),
        db_path=invoice_db,
    )

    assert services.get_invoice_by_order_id("ORD-L2", db_path=invoice_db)["invoice_id"] == inv2["invoice_id"]
    with pytest.raises(InvoiceNotFoundException):
        services.get_invoice("INV-NOPE", db_path=invoice_db)

    unpaid_list, cnt_unpaid = services.list_invoices(payment_status="UNPAID", db_path=invoice_db)
    assert cnt_unpaid == 1
    assert unpaid_list[0]["order_id"] == "ORD-L2"

    summary = services.get_invoice_summary(db_path=invoice_db)
    assert summary["total_invoices"] == 2
    assert summary["paid_invoices"] == 1
    assert summary["unpaid_invoices"] == 1
    assert summary["paid_amount"] == 100000
    assert summary["unpaid_amount"] == 200000


# =============================================================================
# 4. KIỂM THỬ 4 KỊCH BẢN ĐỒNG THỜI & CHỐNG XỬ LÝ LẶP (BẮT BUỘC MỤC 21)
# =============================================================================

def test_concurrency_scenario_1_duplicate_create_invoice(invoice_db: Path):
    """Kịch bản 1: Hai request lập hóa đơn đồng thời cùng order_id và nội dung -> chỉ có 1 hóa đơn."""
    payload = InvoiceCreate(order_id="ORD-CONC-1", customer_id="KH001", total_amount=750000)

    def worker(_):
        return services.create_invoice(payload, db_path=invoice_db)

    with ThreadPoolExecutor(max_workers=2) as ex:
        results = list(ex.map(worker, [1, 2]))

    assert [r[1] for r in results].count(True) == 1
    assert [r[1] for r in results].count(False) == 1
    assert results[0][0]["invoice_id"] == results[1][0]["invoice_id"]

    with get_db_connection(invoice_db) as conn:
        assert conn.execute("SELECT COUNT(*) FROM invoices WHERE order_id = 'ORD-CONC-1';").fetchone()[0] == 1


def test_concurrency_scenario_2_conflicting_create_invoice(invoice_db: Path):
    """Kịch bản 2: Hai request cùng order_id nhưng khác tổng tiền -> 1 thành công, 1 bị từ chối."""
    def worker(amount: int):
        try:
            services.create_invoice(
                InvoiceCreate(order_id="ORD-CONC-2", customer_id="KH001", total_amount=amount),
                db_path=invoice_db,
            )
            return "OK"
        except IdempotencyConflictException:
            return "CONFLICT"

    with ThreadPoolExecutor(max_workers=2) as ex:
        results = list(ex.map(worker, [500000, 900000]))

    assert results.count("OK") == 1
    assert results.count("CONFLICT") == 1


def test_concurrency_scenario_3_concurrent_payment_status_update(invoice_db: Path):
    """Kịch bản 3: Hai request xác nhận thanh toán đồng thời -> chỉ chuyển UNPAID -> PAID 1 lần."""
    inv, _ = services.create_invoice(
        InvoiceCreate(order_id="ORD-CONC-3", customer_id="KH001", total_amount=300000),
        db_path=invoice_db,
    )
    iid = inv["invoice_id"]

    def worker(paid_time: str):
        return services.update_payment_status(
            iid,
            InvoicePaymentStatusUpdate(payment_status=InvoicePaymentStatus.PAID, paid_at=paid_time),
            db_path=invoice_db,
        )

    with ThreadPoolExecutor(max_workers=2) as ex:
        results = list(ex.map(worker, ["2026-11-30T10:00:01+00:00", "2026-11-30T10:00:02+00:00"]))

    assert [r[1] for r in results].count(True) == 1
    assert [r[1] for r in results].count(False) == 1
    assert results[0][0]["paid_at"] == results[1][0]["paid_at"]
