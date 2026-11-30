# Đánh giá Mức độ Sẵn sàng Tích hợp 4 Phân hệ ERP (Integration Readiness)

> **Thời điểm đánh giá:** Sau khi hoàn thành NV07 (Payment Service)  
> **Mục tiêu:** Rà soát kỹ thuật 4 phân hệ trước khi bước vào **NV08 – Xây dựng Integration Service**.

---

## 1. Bảng Đánh giá Tổng hợp 4 Phân hệ

| Phân hệ | Internal API chính | Dữ liệu đầu vào | Dữ liệu đầu ra | Trạng thái | Chống xử lý lặp | Khôi phục sau timeout | Blocker / Điều kiện trước NV08 |
|---|---|---|---|---|---|---|---|
| **Sales Service (:8001)** | `/internal/customers`, `/internal/orders`, `/internal/orders/{id}/status`, `/internal/orders/summary` | `order_id` cấp trước, `customer_id`, `items` (có snapshot `product_name`, `unit_price`) | `OrderResponse`, `CustomerResponse`, `SalesSummaryResponse` | 🟢 Sẵn sàng | `PRIMARY KEY(order_id)` + đối chiếu nội dung | `GET /internal/orders/{order_id}` | Không có blocker; Integration Service cần lấy giá từ Inventory trước khi gọi Sales |
| **Inventory Service (:8002)** | `/internal/products`, `/internal/stock/check`, `/internal/stock/import`, `/internal/stock/export`, `/internal/stock/restore`, `/internal/stock/operations/{op_id}` | `operation_id`, `order_id`, `items` (`product_id`, `quantity`) | `StockCheckResponse`, `StockOperationResponse`, `InventorySummaryResponse` | 🟢 Sẵn sàng | `BEGIN IMMEDIATE` + `UNIQUE(operation_id)` (prefix cho đa dòng) | `GET /internal/stock/operations/{op_id}` | Không có blocker; Integration Service cần truyền `operation_id` ổn định theo `order_id` |
| **Invoice Service (:8003)** | `/internal/invoices`, `/internal/invoices/order/{order_id}`, `/internal/invoices/{id}/payment-status`, `/internal/invoices/{id}/cancel` | `order_id`, `customer_id`, `total_amount`, `payment_status`, `amount` | `InvoiceResponse`, `InvoiceSummaryResponse` | 🟢 Sẵn sàng | `UNIQUE(order_id)` + `BEGIN IMMEDIATE` | `GET /internal/invoices/order/{order_id}` | Lưu ý: `invoices` chưa lưu `transaction_code`; Integration Service phải kiểm tra Payment Service trước khi đồng bộ |
| **Payment Service (:8004)** | `/internal/payments/confirm`, `/internal/payments/transaction/{code}`, `/internal/payments/invoice/{id}/success`, `/internal/payments/summary` | `invoice_id`, `transaction_code`, `amount`, `expected_amount`, `invoice_status`, `payment_method` | `PaymentResponse`, `PaymentSummaryResponse` | 🟢 Sẵn sàng | `UNIQUE(transaction_code)` + Unique Partial Index `uq_payments_invoice_success` | `GET /internal/payments/transaction/{code}` & `/invoice/{id}/success` | Không có blocker; Integration Service phải tra cứu hóa đơn từ Invoice Service để truyền `expected_amount` và `invoice_status` |

---

## 2. Kiểm tra Chi tiết 9 Vấn đề Trọng yếu trước NV08

1. **Idempotency-Key của Public API tạo đơn hàng có được lưu bền vững hay không?**
   - Integration Service sẽ sử dụng `workflow_states.correlation_id` (`UNIQUE`) và/hoặc ánh xạ `Idempotency-Key` -> `order_id` bền vững trong `integration.db` để đảm bảo khi Frontend bấm đúp hoặc retry, không tạo đơn thứ 2.
2. **Cơ chế định danh xuất kho nhiều sản phẩm:**
   - Đã giải quyết hoàn chỉnh ở NV05 bằng `BEGIN IMMEDIATE` + tiền tố `<operation_id>::<idx>:<product_id>`, giữ nguyên `UNIQUE(operation_id)` và đối chiếu toàn bộ nội dung request.
3. **Cơ chế chống hoàn kho trùng:**
   - Đã giải quyết hoàn chỉnh ở NV05 bằng đối chiếu `total_restored + quantity <= total_exported` trong `BEGIN IMMEDIATE`.
4. **Khả năng tra cứu kết quả xuất kho:**
   - Đã có `GET /internal/stock/operations/{operation_id}`.
5. **Khả năng tra cứu hóa đơn theo `order_id`:**
   - Đã có `GET /internal/invoices/order/{order_id}`.
6. **Khả năng phân biệt yêu cầu cập nhật `PAID` lặp với giao dịch khác:**
   - Invoice Service giữ nguyên `paid_at` khi retry `PAID`, và Payment Service chặn 2 giao dịch `SUCCESS` cho cùng 1 hóa đơn bằng Unique Partial Index. Integration Service sẽ điều phối theo đúng thứ tự: tra cứu Payment `SUCCESS` → cập nhật Invoice `PAID`.
7. **Khả năng tra cứu thanh toán theo `transaction_code`:**
   - Đã có `GET /internal/payments/transaction/{transaction_code}` và `GET /internal/payments/invoice/{invoice_id}/success`.
8. **Khả năng xử lý hóa đơn có tổng tiền bằng 0:**
   - `invoices.total_amount >= 0` cho phép 0 VNĐ, nhưng `payments.amount > 0` không cho phép 0 VNĐ. Quy ước cho NV08: nếu hóa đơn `total_amount == 0` (nếu có), Integration Service không gọi Payment Service mà xử lý xác nhận miễn phí hoặc từ chối đơn hàng 0 VNĐ ở tầng nghiệp vụ.
9. **Giới hạn truy cập endpoint nội bộ:**
   - Trong môi trường demo localhost, các phân hệ chạy trên các cổng `8001–8004` tách biệt với cổng `8000` (Public Hub) và `3000` (Frontend). Frontend chỉ gọi `8000`.
