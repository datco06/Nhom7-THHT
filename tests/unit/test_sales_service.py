"""
test_sales_service.py – Kiểm thử tầng Services, Repositories, Transaction,
Trạng thái và Chống xử lý lặp cho Sales Service.
"""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
import pytest
from pydantic import ValidationError

from backend.common.constants import OrderStatus
from backend.common.database_utils import get_db_connection
from backend.common.exceptions import (
    BusinessRuleException,
    CustomerInactiveException,
    CustomerNotFoundException,
    IdempotencyConflictException,
    InvalidOrderStatusException,
    OrderNotFoundException,
    ValidationException,
)
from backend.sales_service.database import init_db
from backend.sales_service import services
from backend.sales_service.schemas import (
    CustomerCreate,
    CustomerUpdate,
    InternalOrderCreate,
    InternalOrderItemCreate,
    OrderStatusUpdate,
    SQLITE_MAX_INT,
)


@pytest.fixture
def sales_db(tmp_path: Path) -> Path:
    """Tạo sales.db tạm thời cho mỗi test case."""
    db_file = tmp_path / "sales.db"
    init_db(db_file)
    return db_file


# =============================================================================
# 1. NHÓM KIỂM THỬ KHÁCH HÀNG
# =============================================================================

def test_customer_create_and_get(sales_db: Path):
    created = services.create_customer(
        CustomerCreate(name="  Nguyễn Văn An  ", phone=" 0912345678 ", email="an@test.com", address="Hà Nội"),
        db_path=sales_db,
    )
    assert created["customer_id"].startswith("KH-")
    assert created["name"] == "Nguyễn Văn An"
    assert created["phone"] == "0912345678"
    assert created["is_active"] == 1

    fetched = services.get_customer(created["customer_id"], db_path=sales_db)
    assert fetched["customer_id"] == created["customer_id"]
    assert fetched["name"] == "Nguyễn Văn An"


def test_customer_get_not_found(sales_db: Path):
    with pytest.raises(CustomerNotFoundException):
        services.get_customer("KH-NOT-FOUND", db_path=sales_db)


def test_customer_reject_blank_name():
    with pytest.raises(ValidationError):
        CustomerCreate(name="   ")


def test_customer_list_pagination_and_search(sales_db: Path):
    services.create_customer(CustomerCreate(name="Trần Văn A", phone="0901111111"), db_path=sales_db)
    services.create_customer(CustomerCreate(name="Lê Thị B", phone="0902222222"), db_path=sales_db)
    c3 = services.create_customer(CustomerCreate(name="Phạm Văn C", phone="0903333333"), db_path=sales_db)
    services.update_customer(c3["customer_id"], CustomerUpdate(is_active=0), db_path=sales_db)

    # Phân trang
    items_p1, total = services.list_customers(page=1, page_size=2, db_path=sales_db)
    assert total == 3
    assert len(items_p1) == 2

    items_p2, _ = services.list_customers(page=2, page_size=2, db_path=sales_db)
    assert len(items_p2) == 1

    # Tìm kiếm theo SĐT
    found, total_found = services.list_customers(search="090222", db_path=sales_db)
    assert total_found == 1
    assert found[0]["name"] == "Lê Thị B"

    # Lọc is_active
    inactive, total_inact = services.list_customers(is_active=0, db_path=sales_db)
    assert total_inact == 1
    assert inactive[0]["customer_id"] == c3["customer_id"]


def test_customer_partial_update_and_null_handling(sales_db: Path):
    c = services.create_customer(
        CustomerCreate(name="Nguyễn A", phone="0911111111", email="a@mail.com", address="HN"),
        db_path=sales_db,
    )
    # Chỉ sửa phone, giữ nguyên name/email/address
    u1 = services.update_customer(c["customer_id"], CustomerUpdate(phone="0999999999"), db_path=sales_db)
    assert u1["phone"] == "0999999999"
    assert u1["email"] == "a@mail.com"

    # Chủ động gửi email=None để xóa email
    u2 = services.update_customer(c["customer_id"], CustomerUpdate(email=None), db_path=sales_db)
    assert u2["email"] is None
    assert u2["phone"] == "0999999999"

    # Ngừng hoạt động
    u3 = services.update_customer(c["customer_id"], CustomerUpdate(is_active=0), db_path=sales_db)
    assert u3["is_active"] == 0


# =============================================================================
# 2. NHÓM KIỂM THỬ ĐƠN HÀNG & TÍNH TOÁN GIÁ
# =============================================================================

def test_create_order_single_and_multiple_items(sales_db: Path):
    cust = services.create_customer(CustomerCreate(name="Khách A"), db_path=sales_db)

    # 1 sản phẩm: 3 * 250.000 = 750.000
    o1, created1 = services.create_order(
        InternalOrderCreate(
            customer_id=cust["customer_id"],
            items=[
                InternalOrderItemCreate(
                    product_id="SP001",
                    product_name="Chuột không dây Logitech",
                    quantity=3,
                    unit_price=250000,
                )
            ],
            note="Đơn 1",
        ),
        db_path=sales_db,
    )
    assert created1 is True
    assert o1["status"] == OrderStatus.PENDING.value
    assert o1["total_amount"] == 750000
    assert len(o1["items"]) == 1
    assert o1["items"][0]["subtotal"] == 750000

    # Nhiều sản phẩm: (2 * 250.000) + (1 * 850.000) = 1.350.000
    o2, created2 = services.create_order(
        InternalOrderCreate(
            customer_id=cust["customer_id"],
            items=[
                InternalOrderItemCreate(product_id="SP001", product_name="Chuột", quantity=2, unit_price=250000),
                InternalOrderItemCreate(product_id="SP002", product_name="Bàn phím", quantity=1, unit_price=850000),
            ],
        ),
        db_path=sales_db,
    )
    assert created2 is True
    assert o2["total_amount"] == 1350000
    assert len(o2["items"]) == 2


def test_create_order_reject_invalid_customer(sales_db: Path):
    # Không tồn tại
    with pytest.raises(CustomerNotFoundException):
        services.create_order(
            InternalOrderCreate(
                customer_id="KH-NONE",
                items=[InternalOrderItemCreate(product_id="SP001", product_name="SP", quantity=1, unit_price=1000)],
            ),
            db_path=sales_db,
        )

    # Ngừng hoạt động
    cust = services.create_customer(CustomerCreate(name="Khách Khóa"), db_path=sales_db)
    services.update_customer(cust["customer_id"], CustomerUpdate(is_active=0), db_path=sales_db)

    with pytest.raises(CustomerInactiveException):
        services.create_order(
            InternalOrderCreate(
                customer_id=cust["customer_id"],
                items=[InternalOrderItemCreate(product_id="SP001", product_name="SP", quantity=1, unit_price=1000)],
            ),
            db_path=sales_db,
        )


def test_create_order_validation_errors(sales_db: Path):
    cust = services.create_customer(CustomerCreate(name="Khách B"), db_path=sales_db)

    # Danh sách rỗng
    with pytest.raises(ValidationError):
        InternalOrderCreate(customer_id=cust["customer_id"], items=[])

    # Số lượng 0 hoặc âm
    with pytest.raises(ValidationError):
        InternalOrderItemCreate(product_id="SP001", product_name="SP", quantity=0, unit_price=1000)
    with pytest.raises(ValidationError):
        InternalOrderItemCreate(product_id="SP001", product_name="SP", quantity=-1, unit_price=1000)

    # Đơn giá âm
    with pytest.raises(ValidationError):
        InternalOrderItemCreate(product_id="SP001", product_name="SP", quantity=1, unit_price=-100)

    # Tràn số nguyên SQLite
    with pytest.raises(ValidationException):
        services.create_order(
            InternalOrderCreate(
                customer_id=cust["customer_id"],
                items=[
                    InternalOrderItemCreate(
                        product_id="SP001",
                        product_name="SP",
                        quantity=2,
                        unit_price=SQLITE_MAX_INT,
                    )
                ],
            ),
            db_path=sales_db,
        )

    # Trùng product_id trong cùng đơn hàng
    with pytest.raises(BusinessRuleException):
        services.create_order(
            InternalOrderCreate(
                customer_id=cust["customer_id"],
                items=[
                    InternalOrderItemCreate(product_id="SP001", product_name="SP 1", quantity=1, unit_price=1000),
                    InternalOrderItemCreate(product_id="SP001", product_name="SP 1", quantity=2, unit_price=1000),
                ],
            ),
            db_path=sales_db,
        )


def test_list_and_filter_orders(sales_db: Path):
    c1 = services.create_customer(CustomerCreate(name="Khách 1"), db_path=sales_db)
    c2 = services.create_customer(CustomerCreate(name="Khách 2"), db_path=sales_db)

    o1, _ = services.create_order(
        InternalOrderCreate(
            order_id="ORD-FILTER-1",
            customer_id=c1["customer_id"],
            items=[InternalOrderItemCreate(product_id="SP001", product_name="SP1", quantity=1, unit_price=10000)],
        ),
        db_path=sales_db,
    )
    o2, _ = services.create_order(
        InternalOrderCreate(
            order_id="ORD-FILTER-2",
            customer_id=c2["customer_id"],
            items=[InternalOrderItemCreate(product_id="SP002", product_name="SP2", quantity=1, unit_price=20000)],
        ),
        db_path=sales_db,
    )
    services.update_order_status(o2["order_id"], OrderStatusUpdate(status=OrderStatus.PROCESSING), db_path=sales_db)

    all_orders, total = services.list_orders(page=1, page_size=10, db_path=sales_db)
    assert total == 2

    by_status, total_proc = services.list_orders(status=OrderStatus.PROCESSING.value, db_path=sales_db)
    assert total_proc == 1
    assert by_status[0]["order_id"] == "ORD-FILTER-2"

    by_cust, total_c1 = services.list_orders(customer_id=c1["customer_id"], db_path=sales_db)
    assert total_c1 == 1
    assert by_cust[0]["order_id"] == "ORD-FILTER-1"


# =============================================================================
# 3. NHÓM KIỂM THỬ TRANSACTION & ROLLBACK
# =============================================================================

def test_order_transaction_rollback_on_item_failure(sales_db: Path):
    cust = services.create_customer(CustomerCreate(name="Khách Rollback"), db_path=sales_db)

    # Giả lập lỗi ở dòng sản phẩm thứ 2 khi insert_order_item
    with patch("backend.sales_service.repositories.OrderRepository.insert_order_item") as mock_insert_item:
        mock_insert_item.side_effect = [None, RuntimeError("Lỗi ghi dòng sản phẩm thứ 2")]

        with pytest.raises(RuntimeError):
            services.create_order(
                InternalOrderCreate(
                    order_id="ORD-ROLLBACK",
                    customer_id=cust["customer_id"],
                    items=[
                        InternalOrderItemCreate(product_id="SP001", product_name="SP1", quantity=1, unit_price=10000),
                        InternalOrderItemCreate(product_id="SP002", product_name="SP2", quantity=1, unit_price=20000),
                    ],
                ),
                db_path=sales_db,
            )

    # Đảm bảo bảng orders và order_items đều không có dữ liệu rác
    with get_db_connection(sales_db) as conn:
        assert conn.execute("SELECT COUNT(*) FROM orders;").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM order_items;").fetchone()[0] == 0


# =============================================================================
# 4. NHÓM KIỂM THỬ TRẠNG THÁI ĐƠN HÀNG
# =============================================================================

def test_order_status_transitions(sales_db: Path):
    cust = services.create_customer(CustomerCreate(name="Khách Status"), db_path=sales_db)
    o, _ = services.create_order(
        InternalOrderCreate(
            order_id="ORD-STAT-1",
            customer_id=cust["customer_id"],
            items=[InternalOrderItemCreate(product_id="SP001", product_name="SP1", quantity=1, unit_price=50000)],
        ),
        db_path=sales_db,
    )
    assert o["status"] == "PENDING"

    # Không thể nhảy cóc từ PENDING sang CONFIRMED hoặc COMPLETED
    with pytest.raises(InvalidOrderStatusException):
        services.update_order_status("ORD-STAT-1", OrderStatusUpdate(status=OrderStatus.CONFIRMED), db_path=sales_db)
    with pytest.raises(InvalidOrderStatusException):
        services.update_order_status("ORD-STAT-1", OrderStatusUpdate(status=OrderStatus.COMPLETED), db_path=sales_db)

    # Hợp lệ: PENDING -> PROCESSING -> CONFIRMED -> COMPLETED
    o = services.update_order_status("ORD-STAT-1", OrderStatusUpdate(status=OrderStatus.PROCESSING), db_path=sales_db)
    assert o["status"] == "PROCESSING"

    o = services.update_order_status("ORD-STAT-1", OrderStatusUpdate(status=OrderStatus.CONFIRMED), db_path=sales_db)
    assert o["status"] == "CONFIRMED"

    o = services.update_order_status("ORD-STAT-1", OrderStatusUpdate(status=OrderStatus.COMPLETED), db_path=sales_db)
    assert o["status"] == "COMPLETED"

    # Trạng thái kết thúc COMPLETED không thể chuyển đi đâu nữa
    with pytest.raises(InvalidOrderStatusException):
        services.update_order_status("ORD-STAT-1", OrderStatusUpdate(status=OrderStatus.CANCELLED), db_path=sales_db)


# =============================================================================
# 5. NHÓM KIỂM THỬ CHỐNG XỬ LÝ LẶP (IDEMPOTENCY & CONCURRENCY)
# =============================================================================

def test_order_idempotency_replay_and_conflict(sales_db: Path):
    cust = services.create_customer(CustomerCreate(name="Khách Idem"), db_path=sales_db)
    payload = InternalOrderCreate(
        order_id="ORD-IDEM-001",
        customer_id=cust["customer_id"],
        items=[InternalOrderItemCreate(product_id="SP001", product_name="Chuột", quantity=2, unit_price=250000)],
        note="Giao nhanh",
    )

    # Lần 1: tạo mới
    o1, created1 = services.create_order(payload, db_path=sales_db)
    assert created1 is True
    assert o1["order_id"] == "ORD-IDEM-001"

    # Lần 2: gửi lại giống hệt -> trả về đơn cũ, không tạo thêm order_items
    o2, created2 = services.create_order(payload, db_path=sales_db)
    assert created2 is False
    assert o2["order_id"] == o1["order_id"]
    assert len(o2["items"]) == 1

    with get_db_connection(sales_db) as conn:
        assert conn.execute("SELECT COUNT(*) FROM orders;").fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM order_items;").fetchone()[0] == 1

    # Lần 3: cùng order_id nhưng đổi số lượng -> phải báo IDEMPOTENCY_CONFLICT
    diff_payload = InternalOrderCreate(
        order_id="ORD-IDEM-001",
        customer_id=cust["customer_id"],
        items=[InternalOrderItemCreate(product_id="SP001", product_name="Chuột", quantity=5, unit_price=250000)],
        note="Giao nhanh",
    )
    with pytest.raises(IdempotencyConflictException):
        services.create_order(diff_payload, db_path=sales_db)


def test_order_concurrent_idempotency(sales_db: Path):
    cust = services.create_customer(CustomerCreate(name="Khách Concurrent"), db_path=sales_db)
    payload = InternalOrderCreate(
        order_id="ORD-CONC-001",
        customer_id=cust["customer_id"],
        items=[InternalOrderItemCreate(product_id="SP001", product_name="Chuột", quantity=1, unit_price=250000)],
    )

    def submit():
        return services.create_order(payload, db_path=sales_db)

    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(executor.map(lambda _: submit(), range(4)))

    created_flags = [r[1] for r in results]
    assert created_flags.count(True) == 1
    assert created_flags.count(False) == 3

    with get_db_connection(sales_db) as conn:
        assert conn.execute("SELECT COUNT(*) FROM orders WHERE order_id = 'ORD-CONC-001';").fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM order_items WHERE order_id = 'ORD-CONC-001';").fetchone()[0] == 1
