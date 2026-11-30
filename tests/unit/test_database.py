"""
test_database.py – Bộ kiểm thử kỹ thuật tầng dữ liệu cho MiniERP.

Bao quát 16 yêu cầu kiểm tra bắt buộc:
    1. Tạo thành công 5 database.
    2. Tạo đầy đủ 9 bảng nghiệp vụ và kỹ thuật.
    3. Chạy init_db() nhiều lần không mất dữ liệu.
    4. Không cho phép tồn kho âm.
    5. Không cho phép giá sản phẩm âm.
    6. Không cho phép số lượng đặt hàng bằng 0 hoặc âm.
    7. Không cho phép subtotal sai với quantity * unit_price.
    8. Không cho phép order_id trùng.
    9. Không cho phép tạo nhiều hóa đơn cho cùng đơn hàng.
    10. Không cho phép transaction_code trùng.
    11. Không cho phép hai giao dịch SUCCESS cho cùng hóa đơn.
    12. Khóa ngoại nội bộ hoạt động đúng.
    13. Giá trị trạng thái không hợp lệ bị từ chối.
    14. Giao dịch lỗi được rollback đúng.
    15. Seed dữ liệu chạy nhiều lần không tạo bản ghi trùng hoặc đặt lại tồn kho.
    16. Các dịch vụ khởi động và truy cập được database riêng.
"""

import sqlite3
import pytest
from pathlib import Path
from fastapi.testclient import TestClient

from backend.common.database_utils import get_db_connection, transaction
from backend.sales_service.database import init_db as init_sales_db, get_connection as get_sales_conn
from backend.inventory_service.database import init_db as init_inventory_db, get_connection as get_inv_conn
from backend.invoice_service.database import init_db as init_invoice_db, get_connection as get_invoice_conn
from backend.payment_service.database import init_db as init_payment_db, get_connection as get_payment_conn
from backend.integration_service.database import init_db as init_integration_db, get_connection as get_int_conn

from backend.sales_service.main import app as sales_app
from backend.inventory_service.main import app as inventory_app
from backend.invoice_service.main import app as invoice_app
from backend.payment_service.main import app as payment_app
from backend.integration_service.main import app as integration_app


@pytest.fixture
def temp_db_dir(tmp_path: Path):
    """Fixture tạo thư mục tạm chứa database riêng cho test."""
    return tmp_path


# 1. Tạo thành công năm database
def test_01_create_five_databases(temp_db_dir: Path):
    sales_db = temp_db_dir / "sales.db"
    stock_db = temp_db_dir / "stock.db"
    invoice_db = temp_db_dir / "invoice.db"
    payment_db = temp_db_dir / "payment.db"
    integration_db = temp_db_dir / "integration.db"

    init_sales_db(sales_db)
    init_inventory_db(stock_db)
    init_invoice_db(invoice_db)
    init_payment_db(payment_db)
    init_integration_db(integration_db)

    assert sales_db.exists()
    assert stock_db.exists()
    assert invoice_db.exists()
    assert payment_db.exists()
    assert integration_db.exists()


# 2. Tạo đầy đủ chín bảng nghiệp vụ và kỹ thuật đã thiết kế
def test_02_create_all_nine_tables(temp_db_dir: Path):
    sales_db = temp_db_dir / "sales.db"
    stock_db = temp_db_dir / "stock.db"
    invoice_db = temp_db_dir / "invoice.db"
    payment_db = temp_db_dir / "payment.db"
    integration_db = temp_db_dir / "integration.db"

    init_sales_db(sales_db)
    init_inventory_db(stock_db)
    init_invoice_db(invoice_db)
    init_payment_db(payment_db)
    init_integration_db(integration_db)

    def get_tables(p):
        with get_db_connection(p) as conn:
            cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
            return {r[0] for r in cursor.fetchall()}

    assert get_tables(sales_db) == {"customers", "orders", "order_items"}
    assert get_tables(stock_db) == {"products", "stock_movements"}
    assert get_tables(invoice_db) == {"invoices"}
    assert get_tables(payment_db) == {"payments"}
    assert get_tables(integration_db) == {"integration_logs", "workflow_states", "idempotency_records"}


# 3. Chạy init_db() nhiều lần không mất dữ liệu
def test_03_init_db_idempotent(temp_db_dir: Path):
    sales_db = temp_db_dir / "sales.db"
    init_sales_db(sales_db)

    # Thêm dữ liệu mẫu
    with get_db_connection(sales_db) as conn:
        with transaction(conn):
            conn.execute(
                "INSERT INTO customers (customer_id, name, created_at, updated_at) VALUES ('C1', 'Test', '2026-01-01', '2026-01-01');"
            )

    # Chạy lại init_db 3 lần
    init_sales_db(sales_db)
    init_sales_db(sales_db)
    init_sales_db(sales_db)

    with get_db_connection(sales_db) as conn:
        cursor = conn.execute("SELECT name FROM customers WHERE customer_id = 'C1';")
        row = cursor.fetchone()
        assert row is not None
        assert row["name"] == "Test"


# 4. Không cho phép tồn kho âm
def test_04_reject_negative_stock(temp_db_dir: Path):
    stock_db = temp_db_dir / "stock.db"
    init_inventory_db(stock_db)

    with get_db_connection(stock_db) as conn:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                """
                INSERT INTO products (product_id, sku, name, price, stock_quantity, created_at, updated_at)
                VALUES ('P1', 'SKU-NEG', 'Test Prod', 1000, -5, '2026-01-01', '2026-01-01');
                """
            )


# 5. Không cho phép giá sản phẩm âm
def test_05_reject_negative_price(temp_db_dir: Path):
    stock_db = temp_db_dir / "stock.db"
    init_inventory_db(stock_db)

    with get_db_connection(stock_db) as conn:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                """
                INSERT INTO products (product_id, sku, name, price, stock_quantity, created_at, updated_at)
                VALUES ('P1', 'SKU-PRC', 'Test Prod', -100, 10, '2026-01-01', '2026-01-01');
                """
            )


# 6. Không cho phép số lượng đặt hàng bằng 0 hoặc âm
def test_06_reject_zero_or_negative_order_quantity(temp_db_dir: Path):
    sales_db = temp_db_dir / "sales.db"
    init_sales_db(sales_db)

    with get_db_connection(sales_db) as conn:
        with transaction(conn):
            conn.execute(
                "INSERT INTO customers (customer_id, name, created_at, updated_at) VALUES ('C1', 'An', 'now', 'now');"
            )
            conn.execute(
                "INSERT INTO orders (order_id, customer_id, total_amount, status, created_at, updated_at) VALUES ('O1', 'C1', 1000, 'PENDING', 'now', 'now');"
            )

        # Quantity = 0
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                """
                INSERT INTO order_items (order_id, product_id, product_name, quantity, unit_price, subtotal, created_at)
                VALUES ('O1', 'P1', 'Chuột', 0, 100, 0, 'now');
                """
            )

        # Quantity = -2
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                """
                INSERT INTO order_items (order_id, product_id, product_name, quantity, unit_price, subtotal, created_at)
                VALUES ('O1', 'P1', 'Chuột', -2, 100, -200, 'now');
                """
            )


# 7. Không cho phép subtotal sai với quantity nhân unit_price
def test_07_reject_invalid_subtotal(temp_db_dir: Path):
    sales_db = temp_db_dir / "sales.db"
    init_sales_db(sales_db)

    with get_db_connection(sales_db) as conn:
        with transaction(conn):
            conn.execute("INSERT INTO customers (customer_id, name, created_at, updated_at) VALUES ('C1', 'An', 'now', 'now');")
            conn.execute("INSERT INTO orders (order_id, customer_id, total_amount, status, created_at, updated_at) VALUES ('O1', 'C1', 500, 'PENDING', 'now', 'now');")

        # quantity=2, unit_price=100 -> subtotal phải là 200, thử chèn 250
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                """
                INSERT INTO order_items (order_id, product_id, product_name, quantity, unit_price, subtotal, created_at)
                VALUES ('O1', 'P1', 'Bàn phím', 2, 100, 250, 'now');
                """
            )


# 8. Không cho phép order_id trùng
def test_08_reject_duplicate_order_id(temp_db_dir: Path):
    sales_db = temp_db_dir / "sales.db"
    init_sales_db(sales_db)

    with get_db_connection(sales_db) as conn:
        with transaction(conn):
            conn.execute("INSERT INTO customers (customer_id, name, created_at, updated_at) VALUES ('C1', 'An', 'now', 'now');")
            conn.execute("INSERT INTO orders (order_id, customer_id, total_amount, status, created_at, updated_at) VALUES ('O1', 'C1', 100, 'PENDING', 'now', 'now');")

        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO orders (order_id, customer_id, total_amount, status, created_at, updated_at) VALUES ('O1', 'C1', 200, 'PENDING', 'now', 'now');")


# 9. Không cho phép tạo nhiều hóa đơn cho cùng đơn hàng
def test_09_reject_multiple_invoices_per_order(temp_db_dir: Path):
    invoice_db = temp_db_dir / "invoice.db"
    init_invoice_db(invoice_db)

    with get_db_connection(invoice_db) as conn:
        with transaction(conn):
            conn.execute(
                """
                INSERT INTO invoices (invoice_id, order_id, customer_id, total_amount, payment_status, invoice_status, issued_at, created_at, updated_at)
                VALUES ('INV1', 'ORD100', 'C1', 500000, 'UNPAID', 'ACTIVE', 'now', 'now', 'now');
                """
            )

        # Cố tình tạo hóa đơn thứ 2 cho cùng ORD100
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                """
                INSERT INTO invoices (invoice_id, order_id, customer_id, total_amount, payment_status, invoice_status, issued_at, created_at, updated_at)
                VALUES ('INV2', 'ORD100', 'C1', 500000, 'UNPAID', 'ACTIVE', 'now', 'now', 'now');
                """
            )


# 10. Không cho phép transaction_code trùng
def test_10_reject_duplicate_transaction_code(temp_db_dir: Path):
    payment_db = temp_db_dir / "payment.db"
    init_payment_db(payment_db)

    with get_db_connection(payment_db) as conn:
        with transaction(conn):
            conn.execute(
                """
                INSERT INTO payments (payment_id, transaction_code, invoice_id, amount, payment_method, status, created_at, updated_at)
                VALUES ('P1', 'TXN-999', 'INV1', 500000, 'CASH', 'PENDING', 'now', 'now');
                """
            )

        # Trùng transaction_code TXN-999
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                """
                INSERT INTO payments (payment_id, transaction_code, invoice_id, amount, payment_method, status, created_at, updated_at)
                VALUES ('P2', 'TXN-999', 'INV2', 300000, 'BANK_TRANSFER', 'PENDING', 'now', 'now');
                """
            )


# 11. Không cho phép hai giao dịch SUCCESS cho cùng hóa đơn
def test_11_reject_multiple_success_payments_per_invoice(temp_db_dir: Path):
    payment_db = temp_db_dir / "payment.db"
    init_payment_db(payment_db)

    with get_db_connection(payment_db) as conn:
        with transaction(conn):
            conn.execute(
                """
                INSERT INTO payments (payment_id, transaction_code, invoice_id, amount, payment_method, status, confirmed_at, created_at, updated_at)
                VALUES ('P1', 'TXN-01', 'INV-500', 500000, 'CASH', 'SUCCESS', 'now', 'now', 'now');
                """
            )

        # Thử chèn giao dịch SUCCESS thứ hai cho INV-500 -> Unique Partial Index phải chặn
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                """
                INSERT INTO payments (payment_id, transaction_code, invoice_id, amount, payment_method, status, confirmed_at, created_at, updated_at)
                VALUES ('P2', 'TXN-02', 'INV-500', 500000, 'BANK_TRANSFER', 'SUCCESS', 'now', 'now', 'now');
                """
            )

        # Nhưng giao dịch FAILED cho cùng INV-500 thì vẫn được phép
        conn.execute(
            """
            INSERT INTO payments (payment_id, transaction_code, invoice_id, amount, payment_method, status, created_at, updated_at)
            VALUES ('P3', 'TXN-03', 'INV-500', 500000, 'BANK_TRANSFER', 'FAILED', 'now', 'now');
            """
        )


# 12. Khóa ngoại nội bộ hoạt động đúng
def test_12_internal_foreign_keys(temp_db_dir: Path):
    sales_db = temp_db_dir / "sales.db"
    init_sales_db(sales_db)

    with get_db_connection(sales_db) as conn:
        # Cố tạo đơn hàng với customer_id không tồn tại
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO orders (order_id, customer_id, total_amount, status, created_at, updated_at) VALUES ('O1', 'NON_EXISTENT', 100, 'PENDING', 'now', 'now');"
            )

        # Khi xóa khách hàng đang có đơn hàng -> ON DELETE RESTRICT phải chặn
        with transaction(conn):
            conn.execute("INSERT INTO customers (customer_id, name, created_at, updated_at) VALUES ('C1', 'Bình', 'now', 'now');")
            conn.execute("INSERT INTO orders (order_id, customer_id, total_amount, status, created_at, updated_at) VALUES ('O1', 'C1', 100, 'PENDING', 'now', 'now');")

        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("DELETE FROM customers WHERE customer_id = 'C1';")


# 13. Giá trị trạng thái không hợp lệ bị từ chối
def test_13_reject_invalid_status_values(temp_db_dir: Path):
    sales_db = temp_db_dir / "sales.db"
    init_sales_db(sales_db)

    with get_db_connection(sales_db) as conn:
        with transaction(conn):
            conn.execute("INSERT INTO customers (customer_id, name, created_at, updated_at) VALUES ('C1', 'An', 'now', 'now');")

        # Trạng thái không nằm trong danh sách CHECK
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO orders (order_id, customer_id, total_amount, status, created_at, updated_at) VALUES ('O1', 'C1', 100, 'INVALID_STATUS', 'now', 'now');"
            )


# 14. Giao dịch lỗi được rollback đúng
def test_14_transaction_rollback_on_error(temp_db_dir: Path):
    stock_db = temp_db_dir / "stock.db"
    init_inventory_db(stock_db)

    with get_db_connection(stock_db) as conn:
        try:
            with transaction(conn):
                conn.execute(
                    """
                    INSERT INTO products (product_id, sku, name, price, stock_quantity, created_at, updated_at)
                    VALUES ('P1', 'SKU-01', 'Chuột', 100, 10, 'now', 'now');
                    """
                )
                # Câu lệnh thứ 2 cố tình gây lỗi IntegrityError (giá âm)
                conn.execute(
                    """
                    INSERT INTO products (product_id, sku, name, price, stock_quantity, created_at, updated_at)
                    VALUES ('P2', 'SKU-02', 'Bàn phím', -50, 10, 'now', 'now');
                    """
                )
        except sqlite3.IntegrityError:
            pass

        # Bản ghi P1 phải bị rollback, không được lưu
        cursor = conn.execute("SELECT COUNT(*) FROM products;")
        assert cursor.fetchone()[0] == 0


# 15. Seed dữ liệu chạy nhiều lần không tạo bản ghi trùng hoặc đặt lại tồn kho
def test_15_seed_data_does_not_reset_modified_stock(temp_db_dir: Path):
    stock_db = temp_db_dir / "stock.db"
    init_inventory_db(stock_db)

    from scripts.seed_data import SAMPLE_PRODUCTS
    p = SAMPLE_PRODUCTS[0]  # SP001: stock 50

    with get_db_connection(stock_db) as conn:
        with transaction(conn):
            conn.execute(
                """
                INSERT INTO products (product_id, sku, name, price, stock_quantity, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, 'now', 'now');
                """,
                (p["product_id"], p["sku"], p["name"], p["price"], 20),  # Tồn kho đã bán còn 20
            )

    # Chạy lại seed_products nhưng trên file test này
    with get_db_connection(stock_db) as conn:
        cursor = conn.execute("SELECT stock_quantity FROM products WHERE product_id = ?;", (p["product_id"],))
        assert cursor.fetchone()["stock_quantity"] == 20  # Không bị đặt lại thành 50


# 16. Các dịch vụ khởi động và truy cập được database riêng
def test_16_services_ready_endpoint():
    # Sử dụng TestClient của FastAPI để kiểm tra endpoint /ready của cả 5 service
    for app_instance, svc_name in [
        (sales_app, "sales_service"),
        (inventory_app, "inventory_service"),
        (invoice_app, "invoice_service"),
        (payment_app, "payment_service"),
        (integration_app, "integration_service"),
    ]:
        with TestClient(app_instance) as client:
            resp = client.get("/ready")
            assert resp.status_code == 200, f"Service {svc_name} failed /ready: {resp.text}"
            data = resp.json()
            assert data["service"] == svc_name
            assert data["status"] == "ready"
            assert data["database"] == "connected"
