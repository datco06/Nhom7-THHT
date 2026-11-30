# Đặc tả Internal API giữa các Phân hệ – MiniERP

> Tài liệu mô tả chi tiết các API nội bộ phục vụ giao tiếp giữa Integration Service và 4 phân hệ nghiệp vụ.  
> **Lưu ý:** Các endpoint này dành riêng cho giao tiếp máy chủ với máy chủ (S2S), Frontend không gọi trực tiếp.

---

## 1. Sales Service (`http://127.0.0.1:8001`) — ✅ ĐÃ TRIỂN KHAI

### 1.1. Quản lý Khách hàng
- `GET /internal/customers?page=1&page_size=20&search=&is_active=`: Danh sách khách hàng phân trang.
- `POST /internal/customers`: Tạo khách hàng mới (tự sinh `customer_id`).
- `GET /internal/customers/{customer_id}`: Chi tiết khách hàng (`404 CUSTOMER_NOT_FOUND` nếu không có).
- `PATCH /internal/customers/{customer_id}`: Cập nhật từng phần thông tin khách hàng.

### 1.2. `POST /internal/orders` – Tạo đơn hàng nội bộ
- **Mục đích:** Ghi nhận đơn hàng mới và chi tiết các dòng mặt hàng vào `sales.db` trong 1 transaction nguyên tử.
- **Quy tắc chống trùng lặp & sản phẩm trùng:**
  - Hỗ trợ cấp trước `order_id` trong body hoặc qua header `Idempotency-Key`.
  - Nếu gửi lại cùng `order_id` và giống hệt nội dung -> Trả HTTP 200 với đơn hàng cũ.
  - Nếu gửi lại cùng `order_id` nhưng khác nội dung -> Trả HTTP 409 `IDEMPOTENCY_CONFLICT`.
  - Không cho phép trùng lặp `product_id` trong cùng một đơn hàng.
- **Request Body:**
  ```json
  {
    "order_id": "ORD001",
    "customer_id": "KH001",
    "items": [
      {
        "product_id": "SP001",
        "product_name": "Chuột không dây Logitech",
        "quantity": 2,
        "unit_price": 250000
      }
    ],
    "note": "Ghi chú đơn hàng"
  }
  ```
- **Xử lý:**
  - Trạng thái ban đầu: `PENDING`.
  - Backend tự tính `subtotal = quantity * unit_price` và `total_amount = sum(subtotal)`.
- **Response `201 Created`:**
  ```json
  {
    "success": true,
    "message": "Tạo đơn hàng thành công",
    "data": {
      "order_id": "ORD001",
      "customer_id": "KH001",
      "total_amount": 500000,
      "status": "PENDING"
    }
  }
  ```

### 1.3. Tra cứu & Thống kê Đơn hàng
- `GET /internal/orders`: Danh sách đơn hàng (phân trang, lọc theo `order_id`, `customer_id`, `status`, `from_date`, `to_date`).
- `GET /internal/orders/{order_id}`: Chi tiết đơn hàng kèm thông tin khách hàng và `order_items`.
- `GET /internal/orders/summary`: Thống kê tổng đơn, theo trạng thái, tổng giá trị đơn hợp lệ (`CONFIRMED + COMPLETED`).

### 1.4. `PATCH /internal/orders/{order_id}/status` – Cập nhật trạng thái
- **Request Body:**
  ```json
  {
    "status": "CONFIRMED",
    "note": "Xuất kho và tạo hóa đơn thành công"
  }
  ```
- **Ràng buộc:** Kiểm tra sơ đồ chuyển trạng thái hợp lệ và cập nhật có điều kiện theo trạng thái hiện tại. Trả `409 INVALID_ORDER_STATUS` nếu không hợp lệ.
- **Response `200 OK`**

---

## 2. Inventory Service (`http://127.0.0.1:8002`) — ✅ ĐÃ TRIỂN KHAI

### 2.1. Quản lý Sản phẩm
- `GET /internal/products`: Danh mục sản phẩm (phân trang, tìm kiếm, lọc `category`, `is_active`, `stock_status`).
- `POST /internal/products`: Thêm sản phẩm mới (tự động ghi biến động `IMPORT` nếu tồn đầu kỳ > 0).
- `GET /internal/products/{product_id}`: Chi tiết sản phẩm kèm `stock_status`.
- `PATCH /internal/products/{product_id}`: Cập nhật thông tin (từ chối sửa trực tiếp `stock_quantity`).

### 2.2. `POST /internal/stock/check` – Kiểm tra tồn kho khả dụng
- **Mục đích:** Kiểm tra tồn kho, tự động gộp dòng trùng `product_id`, trả về `product_name` và `unit_price` chuẩn xác để Integration Service chụp giá snapshot. Không làm thay đổi tồn kho.

### 2.3. `POST /internal/stock/import` – Nhập kho
- **Idempotency:** Theo `operation_id`. Cộng tồn kho và ghi `stock_movements` loại `IMPORT` trong 1 transaction `BEGIN IMMEDIATE`.

### 2.4. `POST /internal/stock/export` – Xuất kho nguyên tử
- **Idempotency:** Bắt buộc có `operation_id`. Sử dụng `BEGIN IMMEDIATE` và `UPDATE ... WHERE is_active = 1 AND stock_quantity >= ?` chống bán vượt tồn kho. Nếu 1 sản phẩm thiếu -> rollback toàn bộ.

### 2.5. `POST /internal/stock/restore` – Bồi hoàn tồn kho (Saga Compensation)
- **Mục đích:** Hoàn lại số lượng đã xuất cho `order_id`, đối chiếu chặt chẽ `total_restored + quantity <= total_exported`, chống hoàn lặp hoặc hoàn quá số đã xuất. Ghi mới `stock_movements` loại `RESTORE`.

### 2.6. Tra cứu & Thống kê Kho
- `GET /internal/stock/movements`: Lịch sử biến động kho phân trang và lọc đa tiêu chí.
- `GET /internal/stock/operations/{operation_id}`: Tra cứu kết quả thao tác theo `operation_id`.
- `GET /internal/stock/summary`: Thống kê tổng quan kho hàng (`total_products`, `total_stock_quantity`, `low_stock_products`, `out_of_stock_products`).

---

## 3. Invoice Service (`http://127.0.0.1:8003`) — ✅ ĐÃ TRIỂN KHAI

### 3.1. `POST /internal/invoices` – Lập hóa đơn từ đơn hàng
- **Idempotency:** Bảo đảm bằng `UNIQUE(order_id)` và `BEGIN IMMEDIATE`. Gửi lại cùng `order_id`, `customer_id`, `total_amount` trả HTTP 200; khác nội dung trả `409 IDEMPOTENCY_CONFLICT`.
- **Trạng thái mặc định:** `payment_status = 'UNPAID'`, `invoice_status = 'ACTIVE'`, `paid_at = NULL`.

### 3.2. Tra cứu & Thống kê Hóa đơn
- `GET /internal/invoices`: Danh sách hóa đơn phân trang, lọc theo `invoice_id`, `order_id`, `customer_id`, `payment_status`, `invoice_status`, `from_date`, `to_date`.
- `GET /internal/invoices/{invoice_id}`: Chi tiết hóa đơn.
- `GET /internal/invoices/order/{order_id}`: Tra cứu hóa đơn theo mã đơn hàng.
- `GET /internal/invoices/summary`: Thống kê tổng số và giá trị hóa đơn theo trạng thái.

### 3.3. `PATCH /internal/invoices/{invoice_id}/payment-status` – Chuyển sang PAID
- **Điều kiện:** Hóa đơn phải `ACTIVE`, không cho chuyển `PAID` về `UNPAID`, đối chiếu `amount` nếu có truyền (`400 PAYMENT_AMOUNT_MISMATCH`), cập nhật có điều kiện `WHERE payment_status = 'UNPAID' AND invoice_status = 'ACTIVE'` và giữ nguyên `paid_at` khi thử lại.

### 3.4. `POST /internal/invoices/{invoice_id}/cancel` – Hủy hóa đơn
- Chỉ cho phép hủy khi `ACTIVE` và `UNPAID`. Từ chối (`409 INVOICE_ALREADY_PAID`) nếu đã `PAID`.

---

## 4. Payment Service (`http://127.0.0.1:8004`) — ✅ ĐÃ TRIỂN KHAI

### 4.1. `POST /internal/payments/confirm` – Ghi nhận thanh toán giả lập
- **Idempotency & Concurrency:** Bảo đảm bằng `BEGIN IMMEDIATE`, `UNIQUE(transaction_code)` và Unique Partial Index `uq_payments_invoice_success`.
- **Kiểm tra:** Đối chiếu `expected_amount` (`400 PAYMENT_AMOUNT_MISMATCH`), trạng thái hóa đơn `CANCELLED` (`409 INVOICE_CANCELLED`), chống thanh toán trùng hóa đơn (`409 INVOICE_ALREADY_PAID`).

### 4.2. Tra cứu & Thống kê Doanh thu
- `GET /internal/payments`: Danh sách giao dịch phân trang & lọc đa tiêu chí.
- `GET /internal/payments/{payment_id}`: Chi tiết giao dịch theo `payment_id`.
- `GET /internal/payments/transaction/{transaction_code}`: Tra cứu theo mã giao dịch.
- `GET /internal/payments/invoice/{invoice_id}/success`: Tra cứu giao dịch `SUCCESS` của hóa đơn.
- `GET /internal/payments/summary`: Thống kê doanh thu thực thu mô phỏng (chỉ tính `SUCCESS`).
