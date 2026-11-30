# Đặc tả API Contract Tổng thể – MiniERP

> **Môn học:** Nhập môn Tích hợp Hệ thống – Học viện Công nghệ Bưu chính Viễn thông (PTIT)  
> **Chủ đề 08:** Tích hợp các phân hệ nghiệp vụ trong hệ thống ERP thu nhỏ  
> **Phiên bản:** 0.3.0 (Chính thức ký kết hợp đồng dữ liệu giữa Backend và Frontend)

---

## 1. Nguyên tắc Giao tiếp và Kiến trúc Hệ thống

1. **Mô hình Hub & Spoke:**
   - **Integration Service (`http://127.0.0.1:8000`)** là Hub trung gian duy nhất tiếp nhận yêu cầu từ Frontend.
   - Frontend **không** gọi trực tiếp các cổng nội bộ của Sales (:8001), Inventory (:8002), Invoice (:8003) hay Payment (:8004).
2. **Quy ước URL:**
   - Public API dành cho Frontend: Tiền tố `/api/...` trên Integration Service (:8000).
   - Internal API giữa các phân hệ: Tiền tố `/internal/...` trên các cổng riêng biệt.
3. **Quy chuẩn dữ liệu:**
   - Định dạng truyền tải: JSON (UTF-8).
   - Tên trường: `snake_case`.
   - Tiền tệ: Số nguyên `INTEGER`, đơn vị VNĐ.
   - Thời gian: Chuỗi ISO 8601 theo giờ chuẩn quốc tế UTC (`2026-11-30T10:00:00+00:00`).

---

## 2. Chuẩn Cấu trúc Phản hồi (Response Envelopes)

### 2.1. Phản hồi thành công chuẩn:
```json
{
  "success": true,
  "message": "Thao tác thành công",
  "data": {},
  "correlation_id": "CORR-20261130-001"
}
```

### 2.2. Phản hồi danh sách có phân trang chuẩn:
```json
{
  "success": true,
  "message": "Lấy danh sách thành công",
  "data": {
    "items": [],
    "pagination": {
      "page": 1,
      "page_size": 20,
      "total_items": 100,
      "total_pages": 5
    }
  },
  "correlation_id": "CORR-20261130-001"
}
```

### 2.3. Phản hồi lỗi chuẩn:
```json
{
  "success": false,
  "message": "Số lượng sản phẩm vượt quá tồn kho",
  "error": {
    "code": "INSUFFICIENT_STOCK",
    "details": {
      "product_id": "SP001",
      "requested_quantity": 60,
      "available_quantity": 50
    }
  },
  "correlation_id": "CORR-20261130-001"
}
```

---

## 3. Danh mục Public API dành cho Frontend (qua Integration :8000)

| STT | Endpoint | Method | Chức năng | Trạng thái |
|:---:|---|:---:|---|:---:|
| 1 | `/api/dashboard/summary` | GET | Lấy 8 chỉ số KPI thống kê tổng hợp | PLANNED |
| 2 | `/api/dashboard/recent-orders` | GET | Lấy danh sách 5 đơn hàng gần nhất | PLANNED |
| 3 | `/api/dashboard/service-status` | GET | Kiểm tra trạng thái và độ trễ 5 phân hệ | PLANNED |
| 4 | `/api/customers` | GET | Lấy danh sách khách hàng có phân trang | PLANNED |
| 5 | `/api/customers` | POST | Tạo mới khách hàng | PLANNED |
| 6 | `/api/customers/{id}` | GET | Chi tiết khách hàng | PLANNED |
| 7 | `/api/customers/{id}` | PATCH | Cập nhật thông tin khách hàng | PLANNED |
| 8 | `/api/products` | GET | Lấy danh mục sản phẩm thiết bị điện tử | PLANNED |
| 9 | `/api/products` | POST | Thêm sản phẩm mới vào danh mục | PLANNED |
| 10 | `/api/products/{id}` | GET | Chi tiết sản phẩm | PLANNED |
| 11 | `/api/products/{id}` | PATCH | Cập nhật thông tin sản phẩm (trừ tồn kho) | PLANNED |
| 12 | `/api/inventory/import` | POST | Nhập thêm hàng vào kho (ghi lịch sử) | PLANNED |
| 13 | `/api/inventory/movements` | GET | Tra cứu lịch sử xuất nhập tồn | PLANNED |
| 14 | `/api/orders` | GET | Danh sách đơn hàng có phân trang | PLANNED |
| 15 | `/api/orders` | POST | Tạo đơn hàng tích hợp (Sales -> Kho -> Hóa đơn) | PLANNED |
| 16 | `/api/orders/{id}` | GET | Chi tiết đơn hàng và các dòng sản phẩm | PLANNED |
| 17 | `/api/orders/{id}/invoice` | GET | Tra cứu hóa đơn của đơn hàng | PLANNED |
| 18 | `/api/invoices` | GET | Danh sách hóa đơn (lọc theo trạng thái) | PLANNED |
| 19 | `/api/invoices/{id}` | GET | Chi tiết hóa đơn | PLANNED |
| 20 | `/api/payments` | GET | Danh sách giao dịch thanh toán | PLANNED |
| 21 | `/api/payments/{id}` | GET | Chi tiết giao dịch thanh toán | PLANNED |
| 22 | `/api/payments/confirm` | POST | Xác nhận thanh toán giả lập và cập nhật hóa đơn | PLANNED |
| 23 | `/api/integration/logs` | GET | Nhật ký tích hợp các bước gọi API giữa các phân hệ | PLANNED |
| 24 | `/api/integration/logs/{id}` | GET | Chi tiết payload gửi/nhận của 1 bước log | PLANNED |
| 25 | `/api/integration/workflows` | GET | Danh sách trạng thái tiến trình Saga Workflow | PLANNED |

---

## 4. Danh mục Internal API phục vụ Tích hợp giữa các Phân hệ

### 4.1. Sales Service (`:8001`)
- `GET /internal/customers`: Danh sách khách hàng nội bộ.
- `GET /internal/customers/{id}`: Tra cứu khách hàng.
- `POST /internal/customers`: Tạo khách hàng mới.
- `POST /internal/orders`: Tạo đơn hàng và chụp giá sản phẩm thời điểm đặt.
- `GET /internal/orders/{id}`: Tra cứu chi tiết đơn hàng.
- `PATCH /internal/orders/{id}/status`: Cập nhật trạng thái đơn hàng (CONFIRMED, CANCELLED, FAILED).

### 4.2. Inventory Service (`:8002`)
- `GET /internal/products`: Danh mục sản phẩm.
- `POST /internal/stock/check`: Kiểm tra tồn kho khả dụng cho danh sách mặt hàng.
- `POST /internal/stock/import`: Nhập kho kèm `operation_id` chống lặp.
- `POST /internal/stock/export`: Xuất kho nguyên tử kèm `operation_id` chống lặp.
- `POST /internal/stock/restore`: Hoàn trả tồn kho (bù trừ Saga khi có lỗi phía sau).
- `GET /internal/stock/operations/{operation_id}`: Kiểm tra trạng thái thao tác kho đã chạy.

### 4.3. Invoice Service (`:8003`)
- `POST /internal/invoices`: Lập hóa đơn từ đơn hàng đã xác nhận.
- `GET /internal/invoices/{id}`: Tra cứu hóa đơn theo ID.
- `GET /internal/invoices/order/{order_id}`: Tra cứu hóa đơn theo mã đơn hàng.
- `PATCH /internal/invoices/{id}/payment-status`: Chuyển trạng thái hóa đơn sang PAID kèm `paid_at`.
- `POST /internal/invoices/{id}/cancel`: Hủy hóa đơn.

### 4.4. Payment Service (`:8004`)
- `POST /internal/payments/confirm`: Tiếp nhận xác nhận thanh toán giả lập.
- `GET /internal/payments/{id}`: Tra cứu giao dịch theo ID.
- `GET /internal/payments/invoice/{invoice_id}/success`: Kiểm tra giao dịch thành công của hóa đơn.

---

## 5. Quy chuẩn Mã lỗi Nghiệp vụ (Error Codes)

Hệ thống sử dụng các mã lỗi chuẩn (chi tiết tại [docs/error_codes.md](file:///Users/nguyenquangdat/Nhom7-THHT/docs/error_codes.md)):
- `INSUFFICIENT_STOCK`: Không đủ tồn kho để đáp ứng đơn hàng (HTTP 400).
- `VALIDATION_ERROR`: Dữ liệu đầu vào sai quy chuẩn (HTTP 422).
- `CUSTOMER_NOT_FOUND` / `PRODUCT_NOT_FOUND` / `ORDER_NOT_FOUND` / `INVOICE_NOT_FOUND`: Không tìm thấy tài nguyên (HTTP 404).
- `DUPLICATE_TRANSACTION`: Trùng mã giao dịch thanh toán (HTTP 409).
- `INVOICE_ALREADY_PAID`: Hóa đơn đã được thanh toán trước đó (HTTP 409).
- `SERVICE_UNAVAILABLE`: Phân hệ nội bộ phụ thuộc không phản hồi (HTTP 503).
- `SERVICE_TIMEOUT`: Cuộc gọi mạng nội bộ bị quá thời gian (HTTP 504).
