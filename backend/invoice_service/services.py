"""
services.py – Logic nghiệp vụ của Invoice Service.

Trách nhiệm:
    - Chứa toàn bộ logic xử lý nghiệp vụ quản lý hóa đơn.
    - Được gọi từ routes.py; không được gọi trực tiếp từ bên ngoài.
    - Tương tác với database thông qua database.py.

Các chức năng dự kiến (chưa triển khai):
    - create_invoice(payload)         – Tạo hóa đơn mới từ thông tin đơn hàng.
    - get_invoice(invoice_id)         – Lấy thông tin hóa đơn.
    - list_invoices()                 – Lấy danh sách hóa đơn.
    - update_invoice_status(id, status) – Cập nhật trạng thái hóa đơn thành 'paid'.

Lưu ý:
    - Chưa triển khai trong giai đoạn này.
    - Hóa đơn chỉ được tạo sau khi đơn hàng được xác nhận bởi Sales Service.
    - Việc cập nhật trạng thái sang 'paid' chỉ xảy ra khi Payment Service
      thông báo thanh toán thành công qua API.
"""


# =============================================================================
# Các hàm nghiệp vụ sẽ được triển khai ở nhiệm vụ tiếp theo
# =============================================================================

# def create_invoice(payload: InvoiceCreate) -> dict:
#     """Tạo hóa đơn mới với trạng thái 'unpaid'."""
#     ...

# def update_invoice_status(invoice_id: int, status: str, paid_at: str | None = None) -> dict:
#     """
#     Cập nhật trạng thái hóa đơn.
#     Chỉ cho phép chuyển: unpaid -> paid | unpaid -> cancelled.
#     """
#     ...
