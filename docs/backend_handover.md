# Tài Liệu Bàn Giao Backend MiniERP (`docs/backend_handover.md`)

## 1. Tổng quan & Kiến trúc
- **Kiến trúc**: Three-Tier Architecture + Hub & Spoke, Database per Service.
- **Các dịch vụ & cổng**:
  - `Integration Service` (API Gateway cho Frontend): `http://127.0.0.1:8000` (Swagger: `/docs`)
  - `Sales Service`: `8001`
  - `Inventory Service`: `8002`
  - `Invoice Service`: `8003`
  - `Payment Service`: `8004`
  - `Frontend` (dự kiến): `3000` (đã mở CORS cho `http://localhost:3000` và `http://127.0.0.1:3000`).

## 2. Hướng dẫn cài đặt & khởi động
1. Tạo và kích hoạt môi trường ảo (Python 3.11+ / đã kiểm thử trên Python 3.14.1):
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. Khởi tạo cấu hình & dữ liệu mẫu:
   ```bash
   cp .env.example .env
   python scripts/init_databases.py
   python scripts/seed_data.py
   ```
3. Khởi động toàn bộ hệ thống:
   ```bash
   python start.py
   ```

## 3. Public API chính thức cho Frontend (Port 8000)
- **Dashboard**: `GET /api/dashboard/summary`, `GET /api/dashboard/recent-orders`, `GET /api/dashboard/services-status`
- **Khách hàng**: `GET /api/customers`, `GET /api/customers/{customer_id}`, `POST /api/customers`
- **Sản phẩm & Kho**: `GET /api/products`, `GET /api/products/{product_id}`, `POST /api/products`, `GET /api/inventory/logs`, `POST /api/inventory/import`
- **Đơn hàng (Saga)**: `GET /api/orders`, `GET /api/orders/{order_id}`, `POST /api/orders` (hỗ trợ header `Idempotency-Key`), `POST /api/orders/{order_id}/cancel`
- **Hóa đơn**: `GET /api/invoices`, `GET /api/invoices/{invoice_id}`
- **Thanh toán (Saga)**: `GET /api/payments`, `GET /api/payments/{payment_id}`, `POST /api/payments/confirm` (hỗ trợ header `Idempotency-Key`)
- **Giám sát & Đối soát**: `GET /api/integration/logs`, `GET /api/integration/logs/{log_id}`, `GET /api/integration/workflows`, `GET /api/integration/workflows/{workflow_id}`, `POST /api/integration/workflows/recover`, `GET /api/integration/statistics`, `GET /api/integration/reconcile`

## 4. Lưu ý cho Frontend
- Frontend chỉ gọi Public API qua cổng `8000`, không gọi trực tiếp cổng `8001`–`8004`.
- Luôn gửi `Idempotency-Key` (UUID) cho `POST /api/orders` và `POST /api/payments/confirm` để tránh xử lý lặp khi người dùng bấm nhiều lần.
- Không tự tính tổng tiền hoặc tự đổi trạng thái đơn hàng/hóa đơn ở phía client.
