# Payment Service

## Giới thiệu

Payment Service là phân hệ **Quản lý Thanh toán** của hệ thống MiniERP.

**Trách nhiệm:**
- Tiếp nhận xác nhận thanh toán giả lập (`CASH`, `BANK_TRANSFER`).
- Đối chiếu số tiền thanh toán với `expected_amount` và kiểm tra trạng thái hóa đơn.
- Chống thanh toán trùng bằng `BEGIN IMMEDIATE`, `UNIQUE(transaction_code)` và Unique Partial Index `uq_payments_invoice_success`.
- Tra cứu giao dịch theo `payment_id`, `transaction_code`, `invoice_id` (`SUCCESS`) và danh sách phân trang.
- Thống kê doanh thu thực thu mô phỏng (chỉ tính `SUCCESS`).
- Lưu trữ dữ liệu độc lập tại `backend/data/payment.db`.

## Thông tin kỹ thuật

| Thuộc tính | Giá trị |
|---|---|
| Framework | FastAPI |
| Port mặc định | 8004 |
| Database | SQLite (`payment.db`) |
| Swagger UI | http://127.0.0.1:8004/docs |

## Danh sách Internal API đã triển khai ✅

| Method | Endpoint | Mô tả |
|---|---|---|
| GET | `/internal/payments/summary` | Thống kê doanh thu thực thu (chỉ tính `SUCCESS`) |
| GET | `/internal/payments` | Danh sách giao dịch phân trang & lọc đa tiêu chí |
| POST | `/internal/payments/confirm` | Xác nhận thanh toán giả lập (Idempotent) |
| GET | `/internal/payments/transaction/{transaction_code}` | Tra cứu theo mã giao dịch |
| GET | `/internal/payments/invoice/{invoice_id}/success` | Tra cứu giao dịch `SUCCESS` của hóa đơn |
| GET | `/internal/payments/{payment_id}` | Tra cứu theo `payment_id` |

## Khởi động và Kiểm thử độc lập

```bash
uvicorn backend.payment_service.main:app --port 8004 --reload
pytest tests/unit/test_payment_service.py tests/integration/test_payment_api.py -v
```

## Trạng thái hiện tại

🟢 **Đã hoàn thiện Internal API** – Toàn bộ 6 Internal API và kiểm thử đồng thời đạt 100%.
