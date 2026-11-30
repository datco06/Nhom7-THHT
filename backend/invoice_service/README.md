# Invoice Service

## Giới thiệu

Invoice Service là phân hệ **Quản lý Hóa đơn** của hệ thống MiniERP.

**Trách nhiệm:**
- Tạo hóa đơn (`UNPAID` / `ACTIVE`) từ đơn hàng đã xác nhận.
- Chống tạo nhiều hóa đơn cho cùng một `order_id` (`UNIQUE` + Idempotency).
- Tra cứu hóa đơn theo `invoice_id`, `order_id` và danh sách phân trang.
- Cập nhật trạng thái thanh toán (`UNPAID -> PAID`) kèm `paid_at` khi có xác nhận nội bộ hợp lệ.
- Hủy hóa đơn (`ACTIVE/UNPAID -> CANCELLED`).
- Lưu trữ dữ liệu độc lập tại `backend/data/invoice.db`.

## Thông tin kỹ thuật

| Thuộc tính | Giá trị |
|---|---|
| Framework | FastAPI |
| Port mặc định | 8003 |
| Database | SQLite (`invoice.db`) |
| Swagger UI | http://127.0.0.1:8003/docs |

## Danh sách Internal API đã triển khai ✅

| Method | Endpoint | Mô tả |
|---|---|---|
| GET | `/internal/invoices/summary` | Thống kê số lượng và giá trị hóa đơn |
| GET | `/internal/invoices` | Danh sách hóa đơn phân trang & lọc đa tiêu chí |
| POST | `/internal/invoices` | Tạo hóa đơn mới (Idempotent theo `order_id`) |
| GET | `/internal/invoices/order/{order_id}` | Tra cứu hóa đơn theo `order_id` |
| GET | `/internal/invoices/{invoice_id}` | Tra cứu hóa đơn theo `invoice_id` |
| PATCH | `/internal/invoices/{invoice_id}/payment-status` | Cập nhật `UNPAID -> PAID` có điều kiện |
| POST | `/internal/invoices/{invoice_id}/cancel` | Hủy hóa đơn (chỉ cho phép khi `UNPAID`) |

## Khởi động và Kiểm thử độc lập

```bash
uvicorn backend.invoice_service.main:app --port 8003 --reload
pytest tests/unit/test_invoice_service.py tests/integration/test_invoice_api.py -v
```

## Trạng thái hiện tại

🟢 **Đã hoàn thiện Internal API** – Toàn bộ 7 Internal API và kiểm thử đồng thời đạt 100%.
