"""
routes.py – REST API endpoints cho Integration Service.

Trách nhiệm:
    - Định nghĩa các API route của Integration Service.
    - Tiếp nhận yêu cầu từ Frontend và điều phối workflow qua workflow.py.
    - Cung cấp endpoint kiểm tra trạng thái toàn bộ hệ thống.

Endpoints dự kiến (chưa triển khai):
    POST   /workflow/place-order   – Khởi tạo workflow tạo đơn hàng tích hợp.
    GET    /services/status        – Kiểm tra trạng thái tất cả phân hệ.
    GET    /logs                   – Lấy danh sách nhật ký tích hợp.
    GET    /logs/{id}              – Lấy chi tiết một bản ghi nhật ký.

Lưu ý:
    - Chưa triển khai logic nghiệp vụ trong giai đoạn này.
    - Frontend chỉ được phép giao tiếp với Integration Service.
    - Integration Service đóng vai trò Hub điều phối tất cả workflow.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/api/v1", tags=["integration"])

# =============================================================================
# Các endpoints sẽ được triển khai ở nhiệm vụ tiếp theo
# =============================================================================

# @router.post("/workflow/place-order")
# async def place_order(payload: PlaceOrderRequest):
#     """Khởi tạo workflow: Sales -> Inventory -> Invoice."""
#     ...

# @router.get("/services/status")
# async def get_services_status():
#     """Kiểm tra trạng thái tất cả phân hệ trong hệ thống."""
#     ...

# @router.get("/logs")
# async def list_logs():
#     """Lấy danh sách nhật ký tích hợp."""
#     ...
