"""
routes.py – REST API endpoints cho Payment Service.

Trách nhiệm:
    - Định nghĩa các API route của Payment Service sử dụng FastAPI APIRouter.
    - Tiếp nhận HTTP request, gọi services.py để xử lý nghiệp vụ,
      và trả về response đã chuẩn hóa.

Endpoints dự kiến (chưa triển khai):
    POST   /payments             – Tiếp nhận xác nhận thanh toán.
    GET    /payments             – Lấy danh sách giao dịch thanh toán.
    GET    /payments/{id}        – Lấy thông tin giao dịch thanh toán.
    GET    /payments/invoice/{id} – Lấy thanh toán theo hóa đơn.

Lưu ý:
    - Chưa triển khai logic nghiệp vụ trong giai đoạn này.
    - Sau khi thanh toán thành công, Payment Service phải thông báo
      cho Invoice Service qua API để cập nhật trạng thái hóa đơn.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/api/v1", tags=["payments"])

# =============================================================================
# Các endpoints sẽ được triển khai ở nhiệm vụ tiếp theo
# =============================================================================

# @router.post("/payments", status_code=201)
# async def create_payment(payload: PaymentCreate):
#     ...

# @router.get("/payments/{payment_id}")
# async def get_payment(payment_id: int):
#     ...
