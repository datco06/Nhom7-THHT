"""
routes.py – REST API endpoints cho Inventory Service.

Trách nhiệm:
    - Định nghĩa các API route của Inventory Service sử dụng FastAPI APIRouter.
    - Tiếp nhận HTTP request, gọi services.py để xử lý nghiệp vụ,
      và trả về response đã chuẩn hóa.

Endpoints dự kiến (chưa triển khai):
    POST   /products               – Thêm sản phẩm mới vào danh mục.
    GET    /products               – Lấy danh sách sản phẩm.
    GET    /products/{id}          – Lấy thông tin sản phẩm theo ID.
    PUT    /products/{id}          – Cập nhật thông tin sản phẩm.
    POST   /stock/check            – Kiểm tra tồn kho cho một sản phẩm.
    POST   /stock/export           – Xuất kho (trừ số lượng tồn).
    GET    /stock/movements        – Lấy lịch sử nhập/xuất kho.

Lưu ý:
    - Chưa triển khai logic nghiệp vụ trong giai đoạn này.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/api/v1", tags=["inventory"])

# =============================================================================
# Các endpoints sẽ được triển khai ở nhiệm vụ tiếp theo
# =============================================================================

# @router.post("/products", status_code=201)
# async def create_product(payload: ProductCreate):
#     ...

# @router.post("/stock/check")
# async def check_stock(payload: StockCheckRequest):
#     ...

# @router.post("/stock/export")
# async def export_stock(payload: StockExportRequest):
#     ...
