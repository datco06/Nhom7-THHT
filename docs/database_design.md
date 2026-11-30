# Thiết kế Cơ sở Dữ liệu – MiniERP

> **Lưu ý:** Tài liệu này mô tả các nhóm dữ liệu **dự kiến**.
> Chưa tạo bảng, migration hoặc dữ liệu mẫu trong giai đoạn v0.1.

## Nguyên tắc thiết kế

- Mỗi phân hệ có file SQLite **riêng** (không dùng chung database).
- Các phân hệ **không** truy cập trực tiếp database của nhau.
- Dữ liệu trao đổi chỉ qua REST API.
- Khóa ngoại xuyên phân hệ **không được** ánh xạ bằng FOREIGN KEY trong SQLite; tính toàn vẹn được đảm bảo qua logic nghiệp vụ.

## 1. Sales Database (`sales.db`)

### Bảng: `customers`

| Cột | Kiểu | Ràng buộc | Mô tả |
|---|---|---|---|
| customer_id | INTEGER | PK AUTOINCREMENT | Khóa chính |
| name | TEXT | NOT NULL | Tên khách hàng |
| email | TEXT | UNIQUE | Email liên hệ |
| phone | TEXT | | Số điện thoại |
| address | TEXT | | Địa chỉ |
| created_at | TEXT | | Thời gian tạo (ISO 8601 UTC) |

### Bảng: `orders`

| Cột | Kiểu | Ràng buộc | Mô tả |
|---|---|---|---|
| order_id | INTEGER | PK AUTOINCREMENT | Khóa chính |
| customer_id | INTEGER | FK → customers | ID khách hàng |
| status | TEXT | NOT NULL | pending / confirmed / cancelled / completed |
| total_amount | REAL | NOT NULL | Tổng giá trị đơn hàng |
| created_at | TEXT | | Thời gian tạo |
| updated_at | TEXT | | Thời gian cập nhật |

### Bảng: `order_items`

| Cột | Kiểu | Ràng buộc | Mô tả |
|---|---|---|---|
| item_id | INTEGER | PK AUTOINCREMENT | Khóa chính |
| order_id | INTEGER | FK → orders | ID đơn hàng |
| product_id | INTEGER | NOT NULL | ID sản phẩm (từ Inventory) |
| product_name | TEXT | NOT NULL | Tên sản phẩm (snapshot) |
| quantity | INTEGER | NOT NULL | Số lượng |
| unit_price | REAL | NOT NULL | Đơn giá tại thời điểm đặt hàng |
| subtotal | REAL | NOT NULL | quantity × unit_price |

---

## 2. Inventory Database (`inventory.db`)

### Bảng: `products`

| Cột | Kiểu | Ràng buộc | Mô tả |
|---|---|---|---|
| product_id | INTEGER | PK AUTOINCREMENT | Khóa chính |
| sku | TEXT | UNIQUE NOT NULL | Mã sản phẩm |
| name | TEXT | NOT NULL | Tên sản phẩm |
| description | TEXT | | Mô tả |
| category | TEXT | | Danh mục (ví dụ: Laptop, Phone) |
| unit_price | REAL | NOT NULL | Đơn giá |
| stock_qty | INTEGER | NOT NULL DEFAULT 0 | Số lượng tồn kho hiện tại |
| created_at | TEXT | | Thời gian tạo |
| updated_at | TEXT | | Thời gian cập nhật |

### Bảng: `stock_movements`

| Cột | Kiểu | Ràng buộc | Mô tả |
|---|---|---|---|
| movement_id | INTEGER | PK AUTOINCREMENT | Khóa chính |
| product_id | INTEGER | FK → products | ID sản phẩm |
| type | TEXT | NOT NULL | import / export / adjustment |
| quantity | INTEGER | NOT NULL | Số lượng thay đổi |
| reference | TEXT | | Mã tham chiếu (order_id, v.v.) |
| note | TEXT | | Ghi chú |
| created_at | TEXT | | Thời gian ghi nhận |

---

## 3. Invoice Database (`invoice.db`)

### Bảng: `invoices`

| Cột | Kiểu | Ràng buộc | Mô tả |
|---|---|---|---|
| invoice_id | INTEGER | PK AUTOINCREMENT | Khóa chính |
| order_id | INTEGER | NOT NULL | ID đơn hàng (từ Sales) |
| customer_id | INTEGER | NOT NULL | ID khách hàng (từ Sales) |
| customer_name | TEXT | NOT NULL | Tên khách hàng (snapshot) |
| total_amount | REAL | NOT NULL | Tổng giá trị hóa đơn |
| status | TEXT | NOT NULL | unpaid / paid / cancelled |
| issued_at | TEXT | | Ngày phát hành |
| paid_at | TEXT | | Ngày thanh toán (NULL nếu chưa thanh toán) |
| due_date | TEXT | | Hạn thanh toán |
| created_at | TEXT | | Thời gian tạo |
| updated_at | TEXT | | Thời gian cập nhật |

---

## 4. Payment Database (`payment.db`)

### Bảng: `payments`

| Cột | Kiểu | Ràng buộc | Mô tả |
|---|---|---|---|
| payment_id | INTEGER | PK AUTOINCREMENT | Khóa chính |
| invoice_id | INTEGER | NOT NULL | ID hóa đơn (từ Invoice) |
| amount | REAL | NOT NULL | Số tiền thanh toán |
| method | TEXT | NOT NULL | cash / bank_transfer / card |
| status | TEXT | NOT NULL | pending / completed / failed / refunded |
| reference | TEXT | | Mã giao dịch ngân hàng / biên lai |
| paid_at | TEXT | | Thời gian xác nhận thanh toán |
| created_at | TEXT | | Thời gian tạo |
| updated_at | TEXT | | Thời gian cập nhật |

---

## 5. Integration Database (`integration.db`)

### Bảng: `integration_logs`

| Cột | Kiểu | Ràng buộc | Mô tả |
|---|---|---|---|
| log_id | INTEGER | PK AUTOINCREMENT | Khóa chính |
| workflow | TEXT | NOT NULL | Tên workflow (place_order, confirm_payment) |
| step | TEXT | NOT NULL | Tên bước trong workflow |
| status | TEXT | NOT NULL | success / failed / skipped |
| request_payload | TEXT | | Dữ liệu gửi đi (JSON string) |
| response_payload | TEXT | | Dữ liệu nhận về (JSON string) |
| error_message | TEXT | | Thông báo lỗi (nếu có) |
| created_at | TEXT | | Thời gian ghi nhật ký (ISO 8601 UTC) |

---

## 6. Lưu ý triển khai

- Tất cả trường thời gian sử dụng **ISO 8601 UTC** (`2024-01-15T08:30:00+00:00`).
- `sqlite3.Row` được dùng để truy cập cột theo tên.
- `PRAGMA foreign_keys = ON` được bật cho mỗi kết nối.
- `PRAGMA journal_mode = WAL` được bật để hỗ trợ đọc đồng thời.
- Bảng sẽ được tạo bằng câu lệnh `CREATE TABLE IF NOT EXISTS` trong `init_db()`.
