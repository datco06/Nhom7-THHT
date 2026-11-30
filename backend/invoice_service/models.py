"""
models.py – Định nghĩa mô hình dữ liệu cho Invoice Service.

Trách nhiệm:
    - Mô tả cấu trúc bảng dữ liệu sẽ được tạo trong invoice.db.
    - Phục vụ làm tài liệu tham chiếu khi triển khai database schema.
    - Chưa tạo bảng thực tế trong giai đoạn này.

Các bảng dự kiến:
    - invoices: Hóa đơn được tạo ra từ đơn hàng đã xác nhận.

Lưu ý:
    - Invoice Service chỉ tạo hóa đơn sau khi Sales Service xác nhận đơn hàng.
    - Trạng thái thanh toán được cập nhật bởi Payment Service thông qua API.
"""

# =============================================================================
# Mô tả cấu trúc bảng (chỉ là comment tài liệu, chưa tạo bảng thực tế)
# =============================================================================

# Bảng invoices:
# - invoice_id      INTEGER  PRIMARY KEY AUTOINCREMENT
# - order_id        INTEGER  (tham chiếu đơn hàng từ Sales Service)
# - customer_id     INTEGER  (tham chiếu khách hàng từ Sales Service)
# - customer_name   TEXT
# - total_amount    REAL     NOT NULL
# - status          TEXT     (unpaid | paid | cancelled)
# - issued_at       TEXT     (ISO 8601)
# - paid_at         TEXT     (ISO 8601, nullable)
# - due_date        TEXT     (ISO 8601)
# - created_at      TEXT     (ISO 8601)
# - updated_at      TEXT     (ISO 8601)
