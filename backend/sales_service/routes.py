"""
routes.py – REST API endpoints cho Sales Service.

Trách nhiệm:
    - Định nghĩa các API route của Sales Service sử dụng FastAPI APIRouter.
    - Tiếp nhận HTTP request, gọi services.py để xử lý nghiệp vụ,
      và trả về response đã chuẩn hóa.

Endpoints dự kiến (chưa triển khai):
    POST   /customers          – Tạo khách hàng mới.
    GET    /customers          – Lấy danh sách khách hàng.
    GET    /customers/{id}     – Lấy thông tin khách hàng theo ID.
    POST   /orders             – Tạo đơn hàng mới.
    GET    /orders             – Lấy danh sách đơn hàng.
    GET    /orders/{id}        – Lấy thông tin đơn hàng theo ID.
    PATCH  /orders/{id}/status – Cập nhật trạng thái đơn hàng.

Lưu ý:
    - Chưa triển khai logic nghiệp vụ trong giai đoạn này.
    - Router này sẽ được đăng ký vào main.py ở nhiệm vụ tiếp theo.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/api/v1", tags=["sales"])

# =============================================================================
# Các endpoints sẽ được triển khai ở nhiệm vụ tiếp theo
# =============================================================================

# @router.post("/customers", status_code=201)
# async def create_customer(payload: CustomerCreate):
#     ...

# @router.get("/customers")
# async def list_customers():
#     ...

# @router.post("/orders", status_code=201)
# async def create_order(payload: OrderCreate):
#     ...
