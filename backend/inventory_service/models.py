"""
models.py – Định nghĩa mô hình dữ liệu cho Inventory Service.

Trách nhiệm:
    - Mô tả cấu trúc bảng dữ liệu sẽ được tạo trong inventory.db.
    - Phục vụ làm tài liệu tham chiếu khi triển khai database schema.
    - Chưa tạo bảng thực tế trong giai đoạn này.

Các bảng dự kiến:
    - products: Danh mục sản phẩm thiết bị điện tử.
    - stock_movements: Lịch sử nhập/xuất kho.

Lưu ý:
    - Sẽ được thay thế bằng câu lệnh CREATE TABLE ở nhiệm vụ thiết kế CSDL.
    - Inventory Service là chủ sở hữu duy nhất của dữ liệu tồn kho.
    - Các phân hệ khác muốn tra cứu tồn kho phải gọi API, không truy cập
      trực tiếp vào inventory.db.
"""

# =============================================================================
# Mô tả cấu trúc bảng (chỉ là comment tài liệu, chưa tạo bảng thực tế)
# =============================================================================

# Bảng products:
# - product_id   INTEGER  PRIMARY KEY AUTOINCREMENT
# - sku          TEXT     UNIQUE NOT NULL
# - name         TEXT     NOT NULL
# - description  TEXT
# - category     TEXT
# - unit_price   REAL     NOT NULL
# - stock_qty    INTEGER  NOT NULL DEFAULT 0
# - created_at   TEXT     (ISO 8601)
# - updated_at   TEXT     (ISO 8601)

# Bảng stock_movements:
# - movement_id  INTEGER  PRIMARY KEY AUTOINCREMENT
# - product_id   INTEGER  FOREIGN KEY -> products(product_id)
# - type         TEXT     (import | export | adjustment)
# - quantity     INTEGER  NOT NULL
# - reference    TEXT     (mã đơn hàng liên quan)
# - note         TEXT
# - created_at   TEXT     (ISO 8601)
