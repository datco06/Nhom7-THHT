# Inventory Service

## Giới thiệu

Inventory Service là phân hệ **Quản lý Kho hàng** của hệ thống MiniERP.

**Trách nhiệm:**
- Quản lý danh mục sản phẩm thiết bị điện tử (`products`) và giá bán chuẩn.
- Kiểm tra khả năng đáp ứng tồn kho (gộp các dòng trùng, chỉ đọc).
- Nhập kho (`IMPORT`), xuất kho nguyên tử nhiều sản phẩm (`EXPORT`), và hoàn kho bù trừ Saga (`RESTORE`).
- Ghi nhận và tra cứu lịch sử biến động kho (`stock_movements`).
- Chống bán vượt tồn kho và chống xử lý lặp lại bằng `BEGIN IMMEDIATE` + `operation_id`.
- Lưu trữ dữ liệu độc lập tại `backend/data/stock.db`.

## Thông tin kỹ thuật

| Thuộc tính | Giá trị |
|---|---|
| Framework | FastAPI |
| Port mặc định | 8002 |
| Database | SQLite (`stock.db`) |
| Swagger UI | http://127.0.0.1:8002/docs |
| Ngưỡng tồn kho thấp mặc định | 5 sản phẩm (`LOW_STOCK_THRESHOLD`) |

## Danh sách Internal API đã triển khai ✅

| Method | Endpoint | Mô tả |
|---|---|---|
| GET | `/internal/products` | Danh mục sản phẩm (phân trang, tìm kiếm, lọc danh mục & `stock_status`) |
| POST | `/internal/products` | Tạo sản phẩm mới (nếu tồn đầu kỳ > 0 tự động ghi biến động `IMPORT`) |
| GET | `/internal/products/{product_id}` | Chi tiết sản phẩm |
| PATCH | `/internal/products/{product_id}` | Cập nhật thông tin sản phẩm (cấm sửa `stock_quantity`) |
| GET | `/internal/stock/summary` | Thống kê kho hàng phục vụ Dashboard |
| POST | `/internal/stock/check` | Kiểm tra khả năng đáp ứng tồn kho |
| POST | `/internal/stock/import` | Nhập kho (Idempotent theo `operation_id`) |
| POST | `/internal/stock/export` | Xuất kho nguyên tử nhiều sản phẩm (chống bán vượt tồn kho) |
| POST | `/internal/stock/restore` | Hoàn kho bù trừ Saga (chống hoàn vượt số đã xuất & hoàn lặp) |
| GET | `/internal/stock/movements` | Tra cứu lịch sử biến động kho |
| GET | `/internal/stock/operations/{operation_id}` | Tra cứu kết quả thao tác theo `operation_id` |

## Khởi động và Kiểm thử độc lập

```bash
uvicorn backend.inventory_service.main:app --port 8002 --reload
pytest tests/unit/test_inventory_service.py tests/integration/test_inventory_api.py -v
```

## Trạng thái hiện tại

🟢 **Đã hoàn thiện Internal API** – Toàn bộ 11 Internal API và 6 kịch bản kiểm thử đồng thời đạt 100%.
