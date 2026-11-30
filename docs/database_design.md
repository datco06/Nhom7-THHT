# Thiết kế Cơ sở Dữ liệu – MiniERP

> **Môn học:** Nhập môn Tích hợp Hệ thống – Học viện Công nghệ Bưu chính Viễn thông (PTIT)  
> **Chủ đề 08:** Tích hợp các phân hệ nghiệp vụ trong hệ thống ERP thu nhỏ  
> **Phiên bản:** 0.2.0 (Hoàn thiện thiết kế & triển khai tầng dữ liệu)

---

## 1. Mô hình Phân tách Cơ sở Dữ liệu (Database per Service)

Hệ thống MiniERP áp dụng nguyên tắc **Database per Service** nhằm bảo đảm tính độc lập, ranh giới dữ liệu và quyền sở hữu (Data Ownership) rõ ràng giữa các phân hệ:

- **Sales Service:** Sở hữu `sales.db` (chứa `customers`, `orders`, `order_items`).
- **Inventory Service:** Sở hữu `stock.db` (chứa `products`, `stock_movements`).
- **Invoice Service:** Sở hữu `invoice.db` (chứa `invoices`).
- **Payment Service:** Sở hữu `payment.db` (chứa `payments`).
- **Integration Service:** Sở hữu `integration.db` (chứa `integration_logs`, `workflow_states`).

### Nguyên tắc kiến trúc dữ liệu bắt buộc:
1. **Không dùng chung một cơ sở dữ liệu:** Mỗi phân hệ kết nối độc lập tới file SQLite của mình.
2. **Không truy vấn chéo (Cross-Database Query):** Tuyệt đối không dùng `ATTACH DATABASE` hoặc truy vấn trực tiếp file `.db` của dịch vụ khác.
3. **Trao đổi dữ liệu thuần túy qua REST API:** Mọi nhu cầu xác thực, kiểm tra tồn kho, tạo hóa đơn hay đối soát đều diễn ra qua giao thức HTTP JSON thông qua Integration Service (Hub).
4. **Khóa ngoại chỉ áp dụng nội bộ:** Khóa ngoại vật lý (`FOREIGN KEY`) chỉ được thiết lập giữa các bảng cùng thuộc một database. Mối liên kết giữa các phân hệ là **quan hệ logic (Logical Reference)**.

---

## 2. Sơ đồ Thực thể Liên kết (Entity-Relationship Diagram)

### Sơ đồ ERD tổng thể các phân hệ và quan hệ logic

```mermaid
erDiagram
    %% SALES SERVICE (sales.db)
    CUSTOMERS ||--o{ ORDERS : "places (FK)"
    ORDERS ||--|{ ORDER_ITEMS : "contains (FK)"

    %% INVENTORY SERVICE (stock.db)
    PRODUCTS ||--o{ STOCK_MOVEMENTS : "tracks (FK)"

    %% INVOICE SERVICE (invoice.db)
    %% INVOICES (Độc lập trong invoice.db)

    %% PAYMENT SERVICE (payment.db)
    %% PAYMENTS (Độc lập trong payment.db)

    %% INTEGRATION SERVICE (integration.db)
    %% INTEGRATION_LOGS & WORKFLOW_STATES

    CUSTOMERS {
        text customer_id PK
        text name
        text phone
        text email
        text address
        integer is_active
        text created_at
        text updated_at
    }

    ORDERS {
        text order_id PK
        text customer_id FK
        integer total_amount
        text status
        text note
        text created_at
        text updated_at
    }

    ORDER_ITEMS {
        integer item_id PK
        text order_id FK
        text product_id "Logical Ref -> stock.db"
        text product_name "Snapshot"
        integer quantity
        integer unit_price "Snapshot"
        integer subtotal
        text created_at
    }

    PRODUCTS {
        text product_id PK
        text sku UK
        text name
        text category
        text description
        integer price
        integer stock_quantity
        text unit
        text image_url
        integer is_active
        text created_at
        text updated_at
    }

    STOCK_MOVEMENTS {
        text movement_id PK
        text operation_id UK
        text product_id FK
        text order_id "Logical Ref -> sales.db"
        text movement_type
        integer quantity
        integer stock_before
        integer stock_after
        text reason
        text created_at
    }

    INVOICES {
        text invoice_id PK
        text order_id UK "Logical Ref -> sales.db"
        text customer_id "Logical Ref -> sales.db"
        integer total_amount
        text payment_status
        text invoice_status
        text issued_at
        text paid_at
        text created_at
        text updated_at
    }

    PAYMENTS {
        text payment_id PK
        text transaction_code UK
        text invoice_id "Logical Ref -> invoice.db"
        text order_id "Logical Ref -> sales.db"
        integer amount
        text payment_method
        text status
        text failure_reason
        text confirmed_at
        text created_at
        text updated_at
    }

    INTEGRATION_LOGS {
        text log_id PK
        text correlation_id
        text order_id
        text invoice_id
        text source_service
        text target_service
        text operation
        text http_method
        text endpoint
        text request_payload
        text response_payload
        integer http_status
        integer duration_ms
        text status
        text error_message
        text created_at
    }

    WORKFLOW_STATES {
        text workflow_id PK
        text correlation_id UK
        text order_id
        text invoice_id
        text workflow_type
        text current_step
        text status
        integer retry_count
        text last_error
        text created_at
        text updated_at
    }
```

---

## 3. Chi tiết Thiết kế Cơ sở Dữ liệu từng Phân hệ

### 3.1. Sales Service (`sales.db`)

Chịu trách nhiệm quản lý thông tin khách hàng và quy trình lập đơn hàng.

#### Bảng `customers`
- **Mục đích:** Lưu trữ hồ sơ đối tác khách hàng mua sắm thiết bị điện tử.
- **Ràng buộc:** `is_active` nhận giá trị 0 hoặc 1.
- **Bảo vệ toàn vẹn:** `ON DELETE RESTRICT` từ bảng `orders` ngăn chặn việc xóa khách hàng đã từng phát sinh đơn hàng.

#### Bảng `orders`
- **Mục đích:** Quản lý vòng đời đơn hàng.
- **Ràng buộc:**
  - `total_amount >= 0` (đơn vị VNĐ, kiểu số nguyên INTEGER).
  - `status IN ('PENDING', 'PROCESSING', 'CONFIRMED', 'REJECTED', 'CANCELLED', 'COMPLETED', 'FAILED')`.
  - Khóa ngoại `customer_id` tham chiếu `customers(customer_id)`.

#### Bảng `order_items`
- **Mục đích:** Chi tiết từng dòng sản phẩm thuộc đơn hàng.
- **Ràng buộc:**
  - `quantity > 0` (không chấp nhận đặt hàng 0 hoặc âm).
  - `unit_price >= 0` (giá snapshot thời điểm đặt).
  - `subtotal >= 0 AND subtotal = quantity * unit_price` (bảo đảm tính toán chính xác tuyệt đối).
  - Khóa ngoại `order_id` tham chiếu `orders(order_id)` với `ON DELETE CASCADE`.
- **Lưu ý nghiệp vụ:** `product_id` là mã logic tham chiếu sang Inventory Service. `product_name` và `unit_price` được chụp lại thời điểm đặt để bảo toàn lịch sử giao dịch khi thông tin sản phẩm trên kho thay đổi.

---

### 3.2. Inventory Service (`stock.db`)

Chịu trách nhiệm quản lý danh mục sản phẩm và toàn bộ biến động kho.

#### Bảng `products`
- **Mục đích:** Quản lý danh mục thiết bị điện tử và số lượng tồn kho khả dụng.
- **Ràng buộc:**
  - `sku UNIQUE NOT NULL`: Mã định danh sản phẩm không được trùng lặp.
  - `price >= 0`: Giá bán tính bằng VNĐ (INTEGER).
  - `stock_quantity >= 0`: CHECK constraint ngăn chặn tồn kho âm ở tầng database.
  - `is_active IN (0, 1)`.

#### Bảng `stock_movements`
- **Mục đích:** Sổ cái ghi nhật ký kiểm kê và biến động xuất/nhập kho.
- **Ràng buộc:**
  - `operation_id UNIQUE NOT NULL`: Chống xử lý lặp lại (Idempotency Key).
  - `movement_type IN ('IMPORT', 'EXPORT', 'RESTORE', 'ADJUSTMENT')`.
  - `quantity > 0`.
  - `stock_before >= 0` và `stock_after >= 0`.
  - Khóa ngoại `product_id` tham chiếu `products(product_id)` với `ON DELETE RESTRICT`.

---

### 3.3. Invoice Service (`invoice.db`)

Chịu trách nhiệm phát hành hóa đơn tài chính khi đơn hàng được xác nhận.

#### Bảng `invoices`
- **Mục đích:** Quản lý nghĩa vụ thanh toán của khách hàng cho đơn hàng.
- **Ràng buộc:**
  - `order_id UNIQUE NOT NULL`: Đảm bảo quy tắc mỗi đơn hàng chỉ được tạo tối đa 1 hóa đơn.
  - `total_amount >= 0`.
  - `payment_status IN ('UNPAID', 'PAID')`.
  - `invoice_status IN ('ACTIVE', 'CANCELLED')`.
  - Ràng buộc trạng thái thanh toán: `CHECK ((payment_status = 'PAID' AND paid_at IS NOT NULL) OR (payment_status != 'PAID'))` (hóa đơn đã thanh toán bắt buộc phải có thời điểm ghi nhận).
  - Ràng buộc hủy hóa đơn: `CHECK (NOT (invoice_status = 'CANCELLED' AND payment_status = 'PAID'))` (hóa đơn đã hủy không thể có trạng thái đã thanh toán).

---

### 3.4. Payment Service (`payment.db`)

Chịu trách nhiệm tiếp nhận và xử lý các giao dịch thanh toán.

#### Bảng `payments`
- **Mục đích:** Bản ghi giao dịch thanh toán tài chính.
- **Ràng buộc:**
  - `transaction_code UNIQUE NOT NULL`: Chống trùng mã giao dịch ngân hàng/hóa đơn.
  - `amount > 0`.
  - `payment_method IN ('CASH', 'BANK_TRANSFER')`.
  - `status IN ('PENDING', 'SUCCESS', 'FAILED')`.
  - Ràng buộc thành công: `CHECK ((status = 'SUCCESS' AND confirmed_at IS NOT NULL) OR (status != 'SUCCESS'))`.
  - **Unique Partial Index:**
    ```sql
    CREATE UNIQUE INDEX IF NOT EXISTS uq_payments_invoice_success 
    ON payments (invoice_id) WHERE status = 'SUCCESS';
    ```
    Bảo đảm quy tắc nghiệp vụ: Mỗi hóa đơn chỉ được phép có **tối đa một giao dịch thành công** (không hỗ trợ thanh toán nhiều lần hoặc thanh toán dư).

---

### 3.5. Integration Service (`integration.db`)

Đóng vai trò Middleware Hub, ghi nhật ký giao tiếp và lưu trữ trạng thái quy trình tích hợp (Saga Workflow).

#### Bảng `integration_logs`
- **Mục đích:** Ghi vết (Traceability) các cuộc gọi API giữa các phân hệ.
- **Ràng buộc:**
  - `correlation_id`: Định danh xuyên suốt một phiên giao dịch người dùng.
  - `status IN ('SUCCESS', 'FAILED', 'TIMEOUT')`.
  - `duration_ms >= 0`.
  - Tuyệt đối không lưu mật khẩu, token hoặc thông tin tài chính nhạy cảm vào `request_payload` hay `response_payload`.

#### Bảng `workflow_states`
- **Mục đích:** Lưu trữ trạng thái điều phối quy trình (Saga State Machine).
- **Ràng buộc:**
  - `correlation_id UNIQUE NOT NULL`.
  - `status IN ('PENDING', 'RUNNING', 'COMPLETED', 'FAILED', 'COMPENSATING', 'COMPENSATED')`.
  - `retry_count >= 0`.

---

## 4. Quản lý Kết nối và Cơ chế Transaction

1. **Cấu hình PRAGMA tiêu chuẩn trên mọi kết nối:**
   ```sql
   PRAGMA foreign_keys = ON;
   PRAGMA journal_mode = WAL;
   PRAGMA busy_timeout = 5000;
   ```
2. **Quản lý Transaction:**
   Sử dụng context manager `transaction(conn)` trong `backend/common/database_utils.py`:
   - Tự động `conn.commit()` khi khối lệnh kết thúc thành công.
   - Tự động `conn.rollback()` khi phát sinh bất kỳ ngoại lệ nào, bảo vệ tính nguyên tử (Atomicity).
3. **Thread-Safety & Lifespan:**
   - Không chia sẻ kết nối SQLite giữa các luồng hoặc request song song.
   - Mỗi request hoặc thao tác mở một kết nối riêng và tự động đóng khi hoàn thành.
   - FastAPI lifespan tự động gọi `init_db()` khi dịch vụ khởi động, hỗ trợ kiểm tra tính sẵn sàng qua endpoint `/ready`.

---

## 5. Sự khác biệt giữa Thiết kế Dữ liệu và Tích hợp qua API

| Đặc điểm | Thiết kế Dữ liệu (Database Layer) | Tích hợp Nghiệp vụ (Integration Layer) |
|---|---|---|
| **Phạm vi** | Giới hạn trong từng phân hệ | Xuyên suốt toàn bộ hệ thống MiniERP |
| **Ràng buộc** | Khóa ngoại vật lý nội bộ, CHECK constraint | REST API Contract, JSON Schema, Saga Workflow |
| **Quyền sở hữu** | Phân hệ toàn quyền kiểm soát bảng của mình | Integration Service điều phối, không sở hữu dữ liệu nghiệp vụ |
| **Độ trễ** | Thao tác đĩa SQLite cục bộ (Microseconds) | Gọi mạng HTTP giữa các port (Milliseconds) |
