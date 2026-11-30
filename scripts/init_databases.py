"""
init_databases.py – Script khởi tạo toàn bộ 5 cơ sở dữ liệu của MiniERP.

Cách dùng:
    python scripts/init_databases.py

Chức năng:
    - Khởi tạo sales.db (customers, orders, order_items).
    - Khởi tạo stock.db (products, stock_movements).
    - Khởi tạo invoice.db (invoices).
    - Khởi tạo payment.db (payments, unique partial index).
    - Khởi tạo integration.db (integration_logs, workflow_states).
    - Có tính idempotent: chạy nhiều lần không làm mất dữ liệu.
"""

import sys
from pathlib import Path

# Thêm thư mục gốc vào PYTHONPATH
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.sales_service.database import init_db as init_sales_db
from backend.inventory_service.database import init_db as init_inventory_db
from backend.invoice_service.database import init_db as init_invoice_db
from backend.payment_service.database import init_db as init_payment_db
from backend.integration_service.database import init_db as init_integration_db
from backend.common.database_utils import get_db_connection
from backend.sales_service.config import settings as sales_cfg
from backend.inventory_service.config import settings as inv_cfg
from backend.invoice_service.config import settings as invoice_cfg
from backend.payment_service.config import settings as pay_cfg
from backend.integration_service.config import settings as int_cfg


def get_tables(db_path: Path) -> list[str]:
    """Lấy danh sách các bảng người dùng trong database."""
    with get_db_connection(db_path) as conn:
        cursor = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';"
        )
        return [row[0] for row in cursor.fetchall()]


def main():
    print("=" * 60)
    print("  Khởi tạo Cơ sở Dữ liệu – MiniERP")
    print("=" * 60)

    databases = [
        ("Sales Service", sales_cfg.database_path, init_sales_db),
        ("Inventory Service", inv_cfg.database_path, init_inventory_db),
        ("Invoice Service", invoice_cfg.database_path, init_invoice_db),
        ("Payment Service", pay_cfg.database_path, init_payment_db),
        ("Integration Service", int_cfg.database_path, init_integration_db),
    ]

    for name, path, init_fn in databases:
        print(f"\n[+] Khởi tạo {name} ({path.name})...")
        init_fn()
        tables = get_tables(path)
        print(f"    ✓ Đường dẫn: {path}")
        print(f"    ✓ Bảng dữ liệu ({len(tables)}): {', '.join(tables)}")

    print("\n" + "=" * 60)
    print("  ✅ Tất cả 5 cơ sở dữ liệu đã được khởi tạo thành công!")
    print("=" * 60)


if __name__ == "__main__":
    main()
