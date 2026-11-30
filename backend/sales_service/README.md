# Sales Service

## Giới thiệu

Sales Service là phân hệ **Quản lý Bán hàng** của hệ thống MiniERP.

**Trách nhiệm:**
- Quản lý thông tin khách hàng (`customers`).
- Quản lý đơn hàng và chi tiết dòng sản phẩm (`orders`, `order_items`).
- Tính toán thành tiền (`subtotal = quantity × unit_price`) và tổng giá trị đơn hàng ở Backend.
- Kiểm soát sơ đồ chuyển trạng thái đơn hàng hợp lệ.
- Chống tạo đơn hàng trùng lặp (Idempotency) dựa trên `order_id` / `Idempotency-Key`.
- Lưu trữ dữ liệu độc lập tại `backend/data/sales.db`.

## Thông tin kỹ thuật

| Thuộc tính | Giá trị |
|---|---|
| Framework | FastAPI |
| Port mặc định | 8001 |
| Database | SQLite (`sales.db`) |
| Swagger UI | http://127.0.0.1:8001/docs |

## Cấu trúc module

| File | Trách nhiệm |
|---|---|
| `main.py` | Khởi tạo FastAPI, lifespan `init_db()`, exception handlers, health/ready endpoints |
| `config.py` | Đọc biến môi trường bằng Pydantic Settings |
| `database.py` | Kết nối `sales.db`, khởi tạo schema idempotent |
| `models.py` | DDL Schema (`customers`, `orders`, `order_items`) và Dataclasses |
| `schemas.py` | Pydantic Schemas với validation chặt chẽ |
| `repositories.py` | Tầng truy xuất dữ liệu SQLite tham số hóa |
| `services.py` | Logic nghiệp vụ, transaction nguyên tử, kiểm soát trạng thái & idempotency |
| `routes.py` | 9 Internal REST API endpoints dưới prefix `/internal` |

## Danh sách Internal API đã triển khai ✅

| Method | Endpoint | Mô tả |
|---|---|---|
| GET | `/internal/customers` | Lấy danh sách khách hàng (phân trang, tìm kiếm, lọc `is_active`) |
| POST | `/internal/customers` | Tạo khách hàng mới (tự sinh mã `KH-XXXXXXXX`) |
| GET | `/internal/customers/{customer_id}` | Chi tiết khách hàng |
| PATCH | `/internal/customers/{customer_id}` | Cập nhật thông tin / ngừng hoạt động khách hàng |
| GET | `/internal/orders/summary` | Thống kê số đơn theo trạng thái và tổng giá trị đơn hợp lệ |
| GET | `/internal/orders` | Danh sách đơn hàng (phân trang, lọc đa tiêu chí) |
| POST | `/internal/orders` | Tạo đơn hàng nội bộ (1 transaction nguyên tử, chống trùng lặp) |
| GET | `/internal/orders/{order_id}` | Chi tiết đơn hàng kèm thông tin khách hàng và `order_items` |
| PATCH | `/internal/orders/{order_id}/status` | Chuyển trạng thái đơn hàng có điều kiện |

## Phụ thuộc tích hợp (chờ các nhiệm vụ tiếp theo)

- **Từ Inventory Service:** Cung cấp `product_name` và `unit_price` chuẩn xác khi Integration Service tạo đơn hàng sang Sales Service.
- **Từ Integration Service:** Điều phối quy trình `PENDING -> PROCESSING -> CONFIRMED` (sau khi xuất kho & lập hóa đơn) và `CONFIRMED -> COMPLETED` (sau khi thanh toán).

## Khởi động và Kiểm thử độc lập

```bash
# Khởi động Sales Service độc lập
uvicorn backend.sales_service.main:app --port 8001 --reload

# Chạy bộ kiểm thử riêng cho Sales Service
pytest tests/unit/test_sales_service.py tests/integration/test_sales_api.py -v
```

## Trạng thái hiện tại

🟢 **Đã hoàn thiện Internal API** – Toàn bộ 9 Internal API và kiểm thử đạt 100%.
