"""
models.py – Định nghĩa mô hình dữ liệu cho Payment Service.

Trách nhiệm:
    - Mô tả cấu trúc bảng dữ liệu sẽ được tạo trong payment.db.
    - Phục vụ làm tài liệu tham chiếu khi triển khai database schema.
    - Chưa tạo bảng thực tế trong giai đoạn này.

Các bảng dự kiến:
    - payments: Bản ghi xác nhận thanh toán cho từng hóa đơn.

Lưu ý:
    - Payment Service tiếp nhận xác nhận thanh toán và thông báo cho
      Invoice Service cập nhật trạng thái hóa đơn thành 'paid'.
    - Payment Service không tự cập nhật trực tiếp vào invoice.db.
"""

# =============================================================================
# Mô tả cấu trúc bảng (chỉ là comment tài liệu, chưa tạo bảng thực tế)
# =============================================================================

# Bảng payments:
# - payment_id    INTEGER  PRIMARY KEY AUTOINCREMENT
# - invoice_id    INTEGER  (tham chiếu hóa đơn từ Invoice Service)
# - amount        REAL     NOT NULL
# - method        TEXT     (cash | bank_transfer | card)
# - status        TEXT     (pending | completed | failed | refunded)
# - reference     TEXT     (mã giao dịch ngân hàng hoặc biên lai)
# - paid_at       TEXT     (ISO 8601)
# - created_at    TEXT     (ISO 8601)
# - updated_at    TEXT     (ISO 8601)
