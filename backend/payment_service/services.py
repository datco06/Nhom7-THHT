"""
services.py – Logic nghiệp vụ của Payment Service.

Trách nhiệm:
    - Chứa toàn bộ logic xử lý nghiệp vụ thanh toán.
    - Được gọi từ routes.py; không được gọi trực tiếp từ bên ngoài.
    - Tương tác với database thông qua database.py.
    - Thông báo cho Invoice Service sau khi thanh toán thành công.

Các chức năng dự kiến (chưa triển khai):
    - create_payment(payload)       – Tiếp nhận xác nhận thanh toán.
    - get_payment(payment_id)       – Lấy thông tin giao dịch.
    - list_payments()               – Lấy danh sách giao dịch.
    - notify_invoice_service(...)   – Gọi Invoice Service cập nhật trạng thái.

Lưu ý:
    - Chưa triển khai trong giai đoạn này.
    - Sau khi lưu bản ghi thanh toán, Payment Service phải gọi API
      Invoice Service để đánh dấu hóa đơn là 'paid'.
    - Payment Service KHÔNG được truy cập trực tiếp invoice.db.
"""


# =============================================================================
# Các hàm nghiệp vụ sẽ được triển khai ở nhiệm vụ tiếp theo
# =============================================================================

# async def create_payment(payload: PaymentCreate) -> dict:
#     """
#     Tiếp nhận xác nhận thanh toán.
#     1. Lưu bản ghi payment vào payment.db.
#     2. Gọi Invoice Service: PATCH /invoices/{id}/status -> {"status": "paid"}.
#     3. Trả về thông tin giao dịch.
#     """
#     ...
