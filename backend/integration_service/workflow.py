"""
workflow.py – Điều phối quy trình nghiệp vụ giữa các phân hệ.

Trách nhiệm:
    - Chứa logic orchestration cho các workflow tích hợp đa phân hệ.
    - Được gọi từ routes.py của Integration Service.
    - Sử dụng api_client.py để giao tiếp với từng phân hệ.
    - Ghi nhật ký mỗi bước thực hiện thông qua integration_logger.py.

Các workflow dự kiến (chưa triển khai):

    Workflow 1 – place_order(payload):
        Bước 1: Gọi Sales Service: POST /api/v1/orders -> Tạo đơn hàng.
        Bước 2: Gọi Inventory Service: POST /api/v1/stock/check -> Kiểm tra tồn kho.
        Bước 3a: Nếu không đủ hàng -> Gọi Sales Service cập nhật status='cancelled'.
        Bước 3b: Nếu đủ hàng -> Gọi Inventory Service: POST /api/v1/stock/export.
        Bước 4: Gọi Invoice Service: POST /api/v1/invoices -> Tạo hóa đơn.
        Bước 5: Trả về kết quả tổng hợp cho Frontend.

    Workflow 2 – confirm_payment(payload):
        Bước 1: Gọi Payment Service: POST /api/v1/payments -> Xác nhận thanh toán.
        Bước 2: Gọi Invoice Service: PATCH /api/v1/invoices/{id}/status -> Cập nhật 'paid'.
        Bước 3: Trả về kết quả cho Frontend.

Lưu ý:
    - Chưa triển khai trong giai đoạn này.
    - Toàn bộ workflow phải có error handling và rollback khi một bước thất bại.
    - Mỗi bước phải được ghi log bằng integration_logger.
"""


# =============================================================================
# Các hàm workflow sẽ được triển khai ở nhiệm vụ tiếp theo
# =============================================================================

# async def place_order(payload: PlaceOrderRequest) -> PlaceOrderResponse:
#     """
#     Điều phối workflow tạo đơn hàng tích hợp.
#     Sales -> Inventory check -> Inventory export -> Invoice create.
#     """
#     ...

# async def confirm_payment(payload: ConfirmPaymentRequest) -> dict:
#     """
#     Điều phối workflow xác nhận thanh toán.
#     Payment create -> Invoice status update.
#     """
#     ...
