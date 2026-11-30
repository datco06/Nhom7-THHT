# Từ điển Dữ liệu (Data Dictionary) – MiniERP

> Tài liệu mô tả chi tiết toàn bộ các bảng, trường dữ liệu, ràng buộc và ví dụ giá trị.  
> **Dành cho:** Toàn bộ thành viên nhóm (Backend, Frontend, Tester).  
> **Lưu ý đối với Frontend:** Frontend không truy cập trực tiếp các bảng này, mà tương tác thông qua REST API do Integration Service cung cấp.

---

## 1. Phân hệ Bán hàng – Sales Service (`sales.db`)

### 1.1. Bảng `customers` (Khách hàng)
| Tên trường | Kiểu dữ liệu | Ý nghĩa | Mặc định | Ràng buộc | Ví dụ dữ liệu |
|---|---|---|---|---|---|
| `customer_id` | TEXT | Mã định danh khách hàng | Không | Khóa chính (PK) | `"KH001"` |
| `name` | TEXT | Họ và tên khách hàng | Không | NOT NULL | `"Nguyễn Văn An"` |
| `phone` | TEXT | Số điện thoại liên hệ | NULL | | `"0912345678"` |
| `email` | TEXT | Địa chỉ thư điện tử | NULL | | `"an.nguyen@example.com"` |
| `address` | TEXT | Địa chỉ giao hàng | NULL | | `"Số 10 Trần Phú, Hà Đông, Hà Nội"` |
| `is_active` | INTEGER | Trạng thái hoạt động | 1 | CHECK (is_active IN (0, 1)) | `1` |
| `created_at` | TEXT | Thời điểm tạo bản ghi (UTC) | Không | ISO 8601 | `"2026-11-30T10:00:00+00:00"` |
| `updated_at` | TEXT | Thời điểm cập nhật cuối (UTC) | Không | ISO 8601 | `"2026-11-30T10:00:00+00:00"` |

### 1.2. Bảng `orders` (Đơn hàng)
| Tên trường | Kiểu dữ liệu | Ý nghĩa | Mặc định | Ràng buộc | Ví dụ dữ liệu |
|---|---|---|---|---|---|
| `order_id` | TEXT | Mã định danh đơn hàng | Không | Khóa chính (PK) | `"ORD-20261130-001"` |
| `customer_id` | TEXT | Mã khách hàng đặt hàng | Không | FK -> customers(customer_id) ON DELETE RESTRICT | `"KH001"` |
| `total_amount` | INTEGER | Tổng tiền đơn hàng (VNĐ) | Không | NOT NULL, CHECK (total_amount >= 0) | `1100000` |
| `status` | TEXT | Trạng thái đơn hàng | Không | NOT NULL, CHECK IN ('PENDING', 'PROCESSING', 'CONFIRMED', 'REJECTED', 'CANCELLED', 'COMPLETED', 'FAILED') | `"CONFIRMED"` |
| `note` | TEXT | Ghi chú từ khách hàng | NULL | | `"Giao hàng giờ hành chính"` |
| `created_at` | TEXT | Thời điểm lập đơn (UTC) | Không | ISO 8601 | `"2026-11-30T10:05:00+00:00"` |
| `updated_at` | TEXT | Thời điểm cập nhật (UTC) | Không | ISO 8601 | `"2026-11-30T10:06:00+00:00"` |

### 1.3. Bảng `order_items` (Chi tiết đơn hàng)
| Tên trường | Kiểu dữ liệu | Ý nghĩa | Mặc định | Ràng buộc | Ví dụ dữ liệu |
|---|---|---|---|---|---|
| `item_id` | INTEGER | Mã dòng đơn hàng | Tự tăng | Khóa chính (PK AUTOINCREMENT) | `1` |
| `order_id` | TEXT | Mã đơn hàng sở hữu | Không | FK -> orders(order_id) ON DELETE CASCADE | `"ORD-20261130-001"` |
| `product_id` | TEXT | Mã sản phẩm (Ref logic) | Không | NOT NULL | `"SP001"` |
| `product_name` | TEXT | Tên sản phẩm thời điểm đặt | Không | NOT NULL | `"Chuột không dây Logitech"` |
| `quantity` | INTEGER | Số lượng đặt mua | Không | NOT NULL, CHECK (quantity > 0) | `2` |
| `unit_price` | INTEGER | Đơn giá tại thời điểm đặt (VNĐ)| Không | NOT NULL, CHECK (unit_price >= 0) | `250000` |
| `subtotal` | INTEGER | Thành tiền của dòng (VNĐ) | Không | NOT NULL, CHECK (subtotal = quantity * unit_price) | `500000` |
| `created_at` | TEXT | Thời điểm thêm vào đơn (UTC) | Không | ISO 8601 | `"2026-11-30T10:05:00+00:00"` |

---

## 2. Phân hệ Kho hàng – Inventory Service (`stock.db`)

### 2.1. Bảng `products` (Danh mục sản phẩm)
| Tên trường | Kiểu dữ liệu | Ý nghĩa | Mặc định | Ràng buộc | Ví dụ dữ liệu |
|---|---|---|---|---|---|
| `product_id` | TEXT | Mã sản phẩm | Không | Khóa chính (PK) | `"SP001"` |
| `sku` | TEXT | Mã quản lý kho (SKU) | Không | UNIQUE, NOT NULL | `"LOGI-M185-WL"` |
| `name` | TEXT | Tên thiết bị điện tử | Không | NOT NULL | `"Chuột không dây Logitech"` |
| `category` | TEXT | Phân loại sản phẩm | NULL | | `"Phụ kiện"` |
| `description` | TEXT | Mô tả chi tiết | NULL | | `"Chuột không dây 2.4GHz pin 12 tháng"` |
| `price` | INTEGER | Đơn giá niêm yết (VNĐ) | Không | NOT NULL, CHECK (price >= 0) | `250000` |
| `stock_quantity` | INTEGER | Số lượng tồn kho hiện tại | Không | NOT NULL, CHECK (stock_quantity >= 0) | `50` |
| `unit` | TEXT | Đơn vị tính | NULL | | `"cái"` |
| `image_url` | TEXT | Ảnh minh họa | NULL | | `"https://..."` |
| `is_active` | INTEGER | Trạng thái kinh doanh | 1 | CHECK (is_active IN (0, 1)) | `1` |
| `created_at` | TEXT | Thời điểm tạo (UTC) | Không | ISO 8601 | `"2026-11-30T09:00:00+00:00"` |
| `updated_at` | TEXT | Thời điểm cập nhật (UTC) | Không | ISO 8601 | `"2026-11-30T09:00:00+00:00"` |

### 2.2. Bảng `stock_movements` (Biến động kho)
| Tên trường | Kiểu dữ liệu | Ý nghĩa | Mặc định | Ràng buộc | Ví dụ dữ liệu |
|---|---|---|---|---|---|
| `movement_id` | TEXT | Mã biến động kho | Không | Khóa chính (PK) | `"MOV-20261130-01"` |
| `operation_id` | TEXT | Mã giao dịch chống lặp | Không | UNIQUE, NOT NULL | `"OP-EXPORT-ORD001"` |
| `product_id` | TEXT | Mã sản phẩm biến động | Không | FK -> products(product_id) ON DELETE RESTRICT | `"SP001"` |
| `order_id` | TEXT | Mã đơn hàng liên quan | NULL | | `"ORD-20261130-001"` |
| `movement_type` | TEXT | Loại biến động | Không | NOT NULL, CHECK IN ('IMPORT', 'EXPORT', 'RESTORE', 'ADJUSTMENT') | `"EXPORT"` |
| `quantity` | INTEGER | Số lượng biến động | Không | NOT NULL, CHECK (quantity > 0) | `2` |
| `stock_before` | INTEGER | Số tồn kho trước biến động | Không | NOT NULL, CHECK (stock_before >= 0) | `50` |
| `stock_after` | INTEGER | Số tồn kho sau biến động | Không | NOT NULL, CHECK (stock_after >= 0) | `48` |
| `reason` | TEXT | Lý do biến động | NULL | | `"Xuất kho theo đơn hàng ORD-001"`|
| `created_at` | TEXT | Thời điểm biến động (UTC) | Không | ISO 8601 | `"2026-11-30T10:06:00+00:00"` |

---

## 3. Phân hệ Hóa đơn – Invoice Service (`invoice.db`)

### 3.1. Bảng `invoices` (Hóa đơn)
| Tên trường | Kiểu dữ liệu | Ý nghĩa | Mặc định | Ràng buộc | Ví dụ dữ liệu |
|---|---|---|---|---|---|
| `invoice_id` | TEXT | Mã định danh hóa đơn | Không | Khóa chính (PK) | `"INV-20261130-001"` |
| `order_id` | TEXT | Mã đơn hàng (Ref logic) | Không | UNIQUE, NOT NULL | `"ORD-20261130-001"` |
| `customer_id` | TEXT | Mã khách hàng (Ref logic) | Không | NOT NULL | `"KH001"` |
| `total_amount` | INTEGER | Số tiền phải thanh toán (VNĐ)| Không | NOT NULL, CHECK (total_amount >= 0) | `500000` |
| `payment_status` | TEXT | Trạng thái thanh toán | 'UNPAID' | CHECK IN ('UNPAID', 'PAID') | `"PAID"` |
| `invoice_status` | TEXT | Trạng thái hóa đơn | 'ACTIVE' | CHECK IN ('ACTIVE', 'CANCELLED') | `"ACTIVE"` |
| `issued_at` | TEXT | Ngày phát hành hóa đơn (UTC)| Không | ISO 8601 | `"2026-11-30T10:06:30+00:00"` |
| `paid_at` | TEXT | Ngày hoàn tất thanh toán (UTC)| NULL | Bắt buộc nếu payment_status='PAID' | `"2026-11-30T10:08:00+00:00"` |
| `created_at` | TEXT | Thời điểm tạo (UTC) | Không | ISO 8601 | `"2026-11-30T10:06:30+00:00"` |
| `updated_at` | TEXT | Thời điểm cập nhật (UTC) | Không | ISO 8601 | `"2026-11-30T10:08:00+00:00"` |

---

## 4. Phân hệ Thanh toán – Payment Service (`payment.db`)

### 4.1. Bảng `payments` (Giao dịch thanh toán)
| Tên trường | Kiểu dữ liệu | Ý nghĩa | Mặc định | Ràng buộc | Ví dụ dữ liệu |
|---|---|---|---|---|---|
| `payment_id` | TEXT | Mã giao dịch thanh toán | Không | Khóa chính (PK) | `"PAY-20261130-001"` |
| `transaction_code` | TEXT | Mã tham chiếu ngân hàng/biên lai | Không | UNIQUE, NOT NULL | `"TXN-VCB-987654"` |
| `invoice_id` | TEXT | Mã hóa đơn thanh toán | Không | NOT NULL, Max 1 SUCCESS qua Partial Index | `"INV-20261130-001"` |
| `order_id` | TEXT | Mã đơn hàng liên quan | NULL | | `"ORD-20261130-001"` |
| `amount` | INTEGER | Số tiền thanh toán (VNĐ) | Không | NOT NULL, CHECK (amount > 0) | `500000` |
| `payment_method` | TEXT | Phương thức thanh toán | Không | CHECK IN ('CASH', 'BANK_TRANSFER') | `"BANK_TRANSFER"` |
| `status` | TEXT | Trạng thái giao dịch | 'PENDING' | CHECK IN ('PENDING', 'SUCCESS', 'FAILED') | `"SUCCESS"` |
| `failure_reason` | TEXT | Lý do thất bại (nếu có) | NULL | | `"Tài khoản không đủ số dư"` |
| `confirmed_at` | TEXT | Thời điểm xác nhận tiền về | NULL | Bắt buộc nếu status='SUCCESS' | `"2026-11-30T10:08:00+00:00"` |
| `created_at` | TEXT | Thời điểm tạo giao dịch (UTC)| Không | ISO 8601 | `"2026-11-30T10:07:30+00:00"` |
| `updated_at` | TEXT | Thời điểm cập nhật (UTC) | Không | ISO 8601 | `"2026-11-30T10:08:00+00:00"` |

---

## 5. Phân hệ Tích hợp – Integration Service (`integration.db`)

### 5.1. Bảng `integration_logs` (Nhật ký tích hợp)
| Tên trường | Kiểu dữ liệu | Ý nghĩa | Mặc định | Ràng buộc | Ví dụ dữ liệu |
|---|---|---|---|---|---|
| `log_id` | TEXT | Mã định danh bản ghi log | Không | Khóa chính (PK) | `"LOG-20261130-001"` |
| `correlation_id`| TEXT | Mã liên kết toàn bộ phiên | Không | NOT NULL | `"CORR-9a8b7c6d"` |
| `order_id` | TEXT | Mã đơn hàng liên quan | NULL | | `"ORD-20261130-001"` |
| `invoice_id` | TEXT | Mã hóa đơn liên quan | NULL | | `"INV-20261130-001"` |
| `source_service`| TEXT | Tên dịch vụ gửi yêu cầu | Không | NOT NULL | `"integration_service"` |
| `target_service`| TEXT | Tên dịch vụ nhận yêu cầu | Không | NOT NULL | `"inventory_service"` |
| `operation` | TEXT | Tên nghiệp vụ thực hiện | Không | NOT NULL | `"export_stock"` |
| `http_method` | TEXT | Phương thức HTTP | Không | NOT NULL | `"POST"` |
| `endpoint` | TEXT | Đường dẫn API | Không | NOT NULL | `"/api/v1/stock/export"` |
| `request_payload`| TEXT | Dữ liệu gửi đi (JSON) | NULL | Không chứa thông tin nhạy cảm | `'{"product_id":"SP001",...}'`|
| `response_payload`|TEXT | Dữ liệu trả về (JSON) | NULL | | `'{"success":true,...}'` |
| `http_status` | INTEGER | Mã HTTP response code | NULL | | `200` |
| `duration_ms` | INTEGER | Thời gian xử lý (mili-giây) | NULL | CHECK (duration_ms >= 0) | `45` |
| `status` | TEXT | Kết quả tích hợp | Không | CHECK IN ('SUCCESS', 'FAILED', 'TIMEOUT') | `"SUCCESS"` |
| `error_message` | TEXT | Chi tiết lỗi nếu thất bại | NULL | | `"Connection timeout after 10s"`|
| `created_at` | TEXT | Thời điểm ghi log (UTC) | Không | ISO 8601 | `"2026-11-30T10:06:05+00:00"` |

### 5.2. Bảng `workflow_states` (Trạng thái điều phối)
| Tên trường | Kiểu dữ liệu | Ý nghĩa | Mặc định | Ràng buộc | Ví dụ dữ liệu |
|---|---|---|---|---|---|
| `workflow_id` | TEXT | Mã định danh workflow | Không | Khóa chính (PK) | `"WF-20261130-001"` |
| `correlation_id`| TEXT | Mã liên kết phiên tích hợp | Không | UNIQUE, NOT NULL | `"CORR-9a8b7c6d"` |
| `order_id` | TEXT | Mã đơn hàng | Không | NOT NULL | `"ORD-20261130-001"` |
| `invoice_id` | TEXT | Mã hóa đơn phát sinh | NULL | | `"INV-20261130-001"` |
| `workflow_type` | TEXT | Loại quy trình | Không | NOT NULL | `"PLACE_ORDER_WORKFLOW"` |
| `current_step` | TEXT | Bước hiện tại | Không | NOT NULL | `"CREATE_INVOICE"` |
| `status` | TEXT | Trạng thái quy trình | Không | CHECK IN ('PENDING', 'RUNNING', 'COMPLETED', 'FAILED', 'COMPENSATING', 'COMPENSATED') | `"COMPLETED"` |
| `retry_count` | INTEGER | Số lần đã thử lại | 0 | CHECK (retry_count >= 0) | `0` |
| `last_error` | TEXT | Lỗi gần nhất | NULL | | `NULL` |
| `created_at` | TEXT | Thời điểm bắt đầu (UTC) | Không | ISO 8601 | `"2026-11-30T10:05:00+00:00"` |
| `updated_at` | TEXT | Thời điểm cập nhật cuối (UTC)| Không | ISO 8601 | `"2026-11-30T10:06:30+00:00"` |
