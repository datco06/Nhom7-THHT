"""
models.py – Định nghĩa mô hình dữ liệu cho Sales Service.

Trách nhiệm:
    - Mô tả cấu trúc bảng dữ liệu sẽ được tạo trong sales.db.
    - Phục vụ làm tài liệu tham chiếu khi triển khai database schema.
    - Chưa tạo bảng thực tế trong giai đoạn này.

Các bảng dự kiến:
    - customers: Thông tin khách hàng.
    - orders: Thông tin đơn hàng.
    - order_items: Chi tiết từng sản phẩm trong đơn hàng.

Lưu ý:
    - Sẽ được thay thế bằng câu lệnh CREATE TABLE ở nhiệm vụ thiết kế CSDL.
    - Không sử dụng ORM trong dự án này; sẽ dùng sqlite3 trực tiếp.
"""

# =============================================================================
# Mô tả cấu trúc bảng (chỉ là comment tài liệu, chưa tạo bảng thực tế)
# =============================================================================

# Bảng customers:
# - customer_id  INTEGER  PRIMARY KEY AUTOINCREMENT
# - name         TEXT     NOT NULL
# - email        TEXT     UNIQUE
# - phone        TEXT
# - address      TEXT
# - created_at   TEXT     (ISO 8601)

# Bảng orders:
# - order_id     INTEGER  PRIMARY KEY AUTOINCREMENT
# - customer_id  INTEGER  FOREIGN KEY -> customers(customer_id)
# - status       TEXT     (pending | confirmed | cancelled | completed)
# - total_amount REAL
# - created_at   TEXT     (ISO 8601)
# - updated_at   TEXT     (ISO 8601)

# Bảng order_items:
# - item_id      INTEGER  PRIMARY KEY AUTOINCREMENT
# - order_id     INTEGER  FOREIGN KEY -> orders(order_id)
# - product_id   INTEGER  (tham chiếu sang Inventory Service qua API)
# - product_name TEXT
# - quantity     INTEGER  NOT NULL
# - unit_price   REAL     NOT NULL
# - subtotal     REAL     NOT NULL
