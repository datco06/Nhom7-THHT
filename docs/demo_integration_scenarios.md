# Kịch Bản Trình Diễn Tích Hợp Hệ Thống MiniERP

## Demo 1: Tích hợp nghiệp vụ thành công (E2E)
- **Mục tiêu**: Chứng minh luồng `Khách hàng -> Sản phẩm -> Đặt hàng -> Thanh toán -> Hoàn tất`.
- **API**: `POST /api/customers`, `POST /api/products`, `POST /api/orders`, `POST /api/payments/confirm`, `GET /api/orders/{order_id}`.
- **Kết quả**: Đơn hàng `CONFIRMED` sau khi xuất kho & lập hóa đơn, chuyển `COMPLETED` sau khi thanh toán `SUCCESS` và hóa đơn `PAID`.

## Demo 2: Không đủ tồn kho
- **Mục tiêu**: Chứng minh hệ thống từ chối khi `quantity > stock_quantity`, không trừ kho sai.
- **API**: `POST /api/orders` -> trả về lỗi nghiệp vụ và ghi log `FAILED`.

## Demo 3: Chống xử lý lặp (Idempotency)
- **Mục tiêu**: Gửi lại cùng `Idempotency-Key` với cùng payload không tạo đơn hàng/thanh toán thứ hai.
- **Kết quả**: Trả về response đã cache; nếu khác payload trả `409 Conflict`.

## Demo 4: Giao dịch bù trừ (Saga Compensation)
- **Mục tiêu**: Khi `Invoice Service` lỗi sau khi đã xuất kho, `compensation.py` tự động hoàn kho và hủy đơn (`CANCELLED`).

## Demo 5: Giám sát, Thống kê & Đối soát
- **API**: `GET /api/dashboard/services-status`, `GET /api/integration/logs`, `GET /api/integration/statistics`, `GET /api/integration/reconcile`, `POST /api/integration/workflows/recover`.
- **Công cụ CLI**: `scripts/recover_workflows.py` và `scripts/check_consistency.py`.
