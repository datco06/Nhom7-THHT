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

## 2. Inventory Service (`http://127.0.0.1:8002`)

### 2.1. `POST /internal/stock/check` – Kiểm tra tồn kho khả dụng
- **Request Body:**
  ```json
  {
    "items": [
      { "product_id": "SP001", "quantity": 2 },
      { "product_id": "SP002", "quantity": 1 }
    ]
  }
  ```
- **Response `200 OK`:**
  ```json
  {
    "success": true,
    "data": {
      "is_all_sufficient": true,
      "results": [
        { "product_id": "SP001", "requested_quantity": 2, "available_quantity": 50, "is_sufficient": true },
        { "product_id": "SP002", "requested_quantity": 1, "available_quantity": 30, "is_sufficient": true }
      ]
    }
  }
  ```

### 2.2. `POST /internal/stock/export` – Xuất kho nguyên tử
- **Idempotency:** Bắt buộc có trường `operation_id`. Nếu gửi lại cùng `operation_id`, hệ thống không trừ kho lần 2 mà trả về kết quả đã thực hiện.
- **Request Body:**
  ```json
  {
    "operation_id": "EXP-ORD001-20261130",
    "order_id": "ORD001",
    "items": [
      { "product_id": "SP001", "quantity": 2 }
    ],
    "reason": "Xuất kho đơn hàng ORD001"
  }
  ```
- **Xử lý:**
  - Thực thi trong một Transaction duy nhất.
  - Giảm `stock_quantity`.
  - Ghi bản ghi vào `stock_movements` loại `EXPORT`.
- **Response `200 OK`**

### 2.3. `POST /internal/stock/restore` – Bồi hoàn tồn kho (Saga Compensation)
- **Mục đích:** Hoàn lại số lượng đã xuất nếu bước tạo hóa đơn phía sau bị lỗi.
- **Request Body:**
  ```json
  {
    "operation_id": "RESTORE-ORD001-20261130",
    "order_id": "ORD001",
    "items": [
      { "product_id": "SP001", "quantity": 2 }
    ],
    "reason": "Hoàn kho do lỗi lập hóa đơn"
  }
  ```

---

## 3. Invoice Service (`http://127.0.0.1:8003`)

### 3.1. `POST /internal/invoices` – Lập hóa đơn từ đơn hàng
- **Request Body:**
  ```json
  {
    "order_id": "ORD001",
    "customer_id": "KH001",
    "total_amount": 750000
  }
  ```
- **Xử lý:**
  - Kiểm tra `order_id` duy nhất (chống tạo 2 hóa đơn cho 1 đơn hàng).
  - Trạng thái ban đầu: `payment_status = 'UNPAID'`, `invoice_status = 'ACTIVE'`.
- **Response `201 Created`**

### 3.2. `PATCH /internal/invoices/{invoice_id}/payment-status` – Chuyển sang PAID
- **Request Body:**
  ```json
  {
    "payment_status": "PAID",
    "paid_at": "2026-11-30T10:15:00+00:00"
  }
  ```

---

## 4. Payment Service (`http://127.0.0.1:8004`)

### 4.1. `POST /internal/payments/confirm` – Ghi nhận thanh toán giả lập
- **Request Body:**
  ```json
  {
    "invoice_id": "INV001",
    "transaction_code": "TXN-VCB-001",
    "amount": 750000,
    "payment_method": "BANK_TRANSFER",
    "order_id": "ORD001"
  }
  ```
- **Xử lý:**
  - Kiểm tra `transaction_code` duy nhất.
  - Kiểm tra Unique Partial Index: Mỗi `invoice_id` chỉ được có 1 bản ghi `SUCCESS`.
- **Response `200 OK`**
