"""
routes.py – REST API endpoints cho Invoice Service.

Trách nhiệm:
    - Định nghĩa các API route của Invoice Service sử dụng FastAPI APIRouter.
    - Tiếp nhận HTTP request, gọi services.py để xử lý nghiệp vụ,
      và trả về response đã chuẩn hóa.

Endpoints dự kiến (chưa triển khai):
    POST   /invoices              – Tạo hóa đơn từ đơn hàng đã xác nhận.
    GET    /invoices              – Lấy danh sách hóa đơn.
    GET    /invoices/{id}         – Lấy thông tin hóa đơn theo ID.
    PATCH  /invoices/{id}/status  – Cập nhật trạng thái hóa đơn.

Lưu ý:
    - Chưa triển khai logic nghiệp vụ trong giai đoạn này.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/api/v1", tags=["invoices"])

# =============================================================================
# Các endpoints sẽ được triển khai ở nhiệm vụ tiếp theo
# =============================================================================

# @router.post("/invoices", status_code=201)
# async def create_invoice(payload: InvoiceCreate):
#     ...

# @router.get("/invoices/{invoice_id}")
# async def get_invoice(invoice_id: int):
#     ...

# @router.patch("/invoices/{invoice_id}/status")
# async def update_invoice_status(invoice_id: int, payload: InvoiceStatusUpdate):
#     ...
