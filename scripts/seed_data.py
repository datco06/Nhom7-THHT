"""
seed_data.py – Script nạp dữ liệu mẫu (Seeding) cho MiniERP.

Cách dùng:
    python scripts/seed_data.py

Dữ liệu mẫu bao gồm:
    - 5 Khách hàng mẫu (KH001 -> KH005).
    - 10 Sản phẩm thiết bị điện tử mẫu (SP001 -> SP010).

Nguyên tắc an toàn:
    - Idempotent: Chạy nhiều lần không tạo bản ghi trùng lặp.
    - Không ghi đè hoặc đặt lại tồn kho nếu sản phẩm đã tồn tại.
    - Không tự động tạo đơn hàng, hóa đơn hay thanh toán giả lập.
"""

import sys
from datetime import datetime, timezone
from pathlib import Path

# Thêm thư mục gốc vào PYTHONPATH
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.sales_service.database import init_db as init_sales_db
from backend.inventory_service.database import init_db as init_inventory_db
from backend.sales_service.config import settings as sales_cfg
from backend.inventory_service.config import settings as inv_cfg
from backend.common.database_utils import get_db_connection, transaction


def utc_now_iso() -> str:
    return datetime.now(tz=timezone.utc).isoformat()


SAMPLE_CUSTOMERS = [
    {
        "customer_id": "KH001",
        "name": "Nguyễn Văn An",
        "phone": "0912345678",
        "email": "an.nguyen@example.com",
        "address": "Số 10, Phố Trần Phú, Hà Đông, Hà Nội",
    },
    {
        "customer_id": "KH002",
        "name": "Trần Thị Bình",
        "phone": "0987654321",
        "email": "binh.tran@example.com",
        "address": "Số 25, Đường Nguyễn Trãi, Thanh Xuân, Hà Nội",
    },
    {
        "customer_id": "KH003",
        "name": "Lê Hoàng Cường",
        "phone": "0905123456",
        "email": "cuong.le@example.com",
        "address": "Số 88, Phố Cầu Giấy, Cầu Giấy, Hà Nội",
    },
    {
        "customer_id": "KH004",
        "name": "Phạm Minh Dũng",
        "phone": "0934567890",
        "email": "dung.pham@example.com",
        "address": "Tầng 5, Tòa nhà A, Hai Bà Trưng, Hà Nội",
    },
    {
        "customer_id": "KH005",
        "name": "Hoàng Thu Em",
        "phone": "0971234567",
        "email": "em.hoang@example.com",
        "address": "Số 12, Ngõ 45, Đống Đa, Hà Nội",
    },
]

SAMPLE_PRODUCTS = [
    {
        "product_id": "SP001",
        "sku": "LOGI-M185-WL",
        "name": "Chuột không dây Logitech",
        "category": "Phụ kiện",
        "description": "Chuột không dây 2.4GHz pin 12 tháng",
        "price": 250000,
        "stock_quantity": 50,
        "unit": "cái",
        "image_url": None,
    },
    {
        "product_id": "SP002",
        "sku": "KB-MECH-RGB",
        "name": "Bàn phím cơ",
        "category": "Phụ kiện",
        "description": "Bàn phím cơ Blue Switch đèn LED RGB",
        "price": 850000,
        "stock_quantity": 30,
        "unit": "cái",
        "image_url": None,
    },
    {
        "product_id": "SP003",
        "sku": "HP-BT-ENC",
        "name": "Tai nghe Bluetooth",
        "category": "Âm thanh",
        "description": "Tai nghe chống ồn ENC pin 30 giờ",
        "price": 450000,
        "stock_quantity": 25,
        "unit": "cái",
        "image_url": None,
    },
    {
        "product_id": "SP004",
        "sku": "MON-24-IPS",
        "name": "Màn hình 24 inch",
        "category": "Màn hình",
        "description": "Màn hình Full HD IPS 75Hz viền mỏng",
        "price": 3200000,
        "stock_quantity": 15,
        "unit": "cái",
        "image_url": None,
    },
    {
        "product_id": "SP005",
        "sku": "CAM-FHD-1080",
        "name": "Webcam Full HD",
        "category": "Thiết bị ghi hình",
        "description": "Webcam 1080p tích hợp mic lọc ồn",
        "price": 650000,
        "stock_quantity": 20,
        "unit": "cái",
        "image_url": None,
    },
    {
        "product_id": "SP006",
        "sku": "USB-64-30",
        "name": "USB 64GB",
        "category": "Lưu trữ",
        "description": "USB 3.0 tốc độ cao vỏ kim loại",
        "price": 150000,
        "stock_quantity": 100,
        "unit": "cái",
        "image_url": None,
    },
    {
        "product_id": "SP007",
        "sku": "SSD-NVME-512",
        "name": "SSD 512GB",
        "category": "Lưu trữ",
        "description": "SSD NVMe M.2 PCIe Gen 3x4 tốc độ 2400MB/s",
        "price": 1100000,
        "stock_quantity": 40,
        "unit": "cái",
        "image_url": None,
    },
    {
        "product_id": "SP008",
        "sku": "HUB-USBC-6IN1",
        "name": "Hub USB-C",
        "category": "Phụ kiện",
        "description": "Hub đa năng USB-C sang HDMI, USB 3.0, PD 100W",
        "price": 350000,
        "stock_quantity": 35,
        "unit": "cái",
        "image_url": None,
    },
    {
        "product_id": "SP009",
        "sku": "CAB-HDMI-20",
        "name": "Cáp HDMI",
        "category": "Cáp kết nối",
        "description": "Cáp HDMI 2.0 bọc dù dài 2m hỗ trợ 4K 60Hz",
        "price": 120000,
        "stock_quantity": 0,  # Hết hàng phục vụ test nghiệp vụ
        "unit": "sợi",
        "image_url": None,
    },
    {
        "product_id": "SP010",
        "sku": "SPK-PC-20",
        "name": "Loa máy tính",
        "category": "Âm thanh",
        "description": "Bộ loa 2.0 công suất 10W cấp nguồn USB",
        "price": 550000,
        "stock_quantity": 5,   # Tồn kho thấp phục vụ test nghiệp vụ
        "unit": "bộ",
        "image_url": None,
    },
]


def seed_customers() -> tuple[int, int]:
    """
    Nạp danh sách khách hàng mẫu vào sales.db.
    Returns: (số khách hàng mới thêm, số khách hàng đã tồn tại)
    """
    init_sales_db()
    inserted = 0
    skipped = 0
    now = utc_now_iso()

    with get_db_connection(sales_cfg.database_path) as conn:
        with transaction(conn):
            for c in SAMPLE_CUSTOMERS:
                cursor = conn.execute(
                    "SELECT 1 FROM customers WHERE customer_id = ?;", (c["customer_id"],)
                )
                if cursor.fetchone():
                    skipped += 1
                    continue

                conn.execute(
                    """
                    INSERT INTO customers (customer_id, name, phone, email, address, is_active, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, 1, ?, ?);
                    """,
                    (c["customer_id"], c["name"], c["phone"], c["email"], c["address"], now, now),
                )
                inserted += 1
    return inserted, skipped


def seed_products() -> tuple[int, int]:
    """
    Nạp danh sách sản phẩm mẫu vào stock.db.
    Returns: (số sản phẩm mới thêm, số sản phẩm đã tồn tại)
    """
    init_inventory_db()
    inserted = 0
    skipped = 0
    now = utc_now_iso()

    with get_db_connection(inv_cfg.database_path) as conn:
        with transaction(conn):
            for p in SAMPLE_PRODUCTS:
                cursor = conn.execute(
                    "SELECT 1 FROM products WHERE product_id = ? OR sku = ?;",
                    (p["product_id"], p["sku"]),
                )
                if cursor.fetchone():
                    skipped += 1
                    continue

                conn.execute(
                    """
                    INSERT INTO products (
                        product_id, sku, name, category, description,
                        price, stock_quantity, unit, image_url, is_active,
                        created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?);
                    """,
                    (
                        p["product_id"],
                        p["sku"],
                        p["name"],
                        p["category"],
                        p["description"],
                        p["price"],
                        p["stock_quantity"],
                        p["unit"],
                        p["image_url"],
                        now,
                        now,
                    ),
                )
                # Ghi lịch sử nhập kho ban đầu (nếu tồn kho > 0)
                if p["stock_quantity"] > 0:
                    op_id = f"INIT-STOCK-{p['product_id']}"
                    mv_id = f"MOV-INIT-{p['product_id']}"
                    conn.execute(
                        """
                        INSERT INTO stock_movements (
                            movement_id, operation_id, product_id, order_id,
                            movement_type, quantity, stock_before, stock_after,
                            reason, created_at
                        ) VALUES (?, ?, ?, NULL, 'IMPORT', ?, 0, ?, 'Khởi tạo tồn kho ban đầu', ?);
                        """,
                        (mv_id, op_id, p["product_id"], p["stock_quantity"], p["stock_quantity"], now),
                    )
                inserted += 1
    return inserted, skipped


def main():
    print("=" * 60)
    print("  Nạp Dữ liệu Mẫu (Seeding) – MiniERP")
    print("=" * 60)

    print("\n[+] Đang nạp khách hàng mẫu vào sales.db...")
    c_new, c_skip = seed_customers()
    print(f"    ✓ Thêm mới: {c_new} khách hàng | Đã tồn tại (bỏ qua): {c_skip}")

    print("\n[+] Đang nạp sản phẩm mẫu vào stock.db...")
    p_new, p_skip = seed_products()
    print(f"    ✓ Thêm mới: {p_new} sản phẩm | Đã tồn tại (bỏ qua): {p_skip}")

    print("\n" + "=" * 60)
    print("  ✅ Quá trình nạp dữ liệu mẫu hoàn tất thành công!")
    print("=" * 60)


if __name__ == "__main__":
    main()
