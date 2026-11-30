# BÁO CÁO HOÀN THÀNH NHIỆM VỤ 02 – THIẾT KẾ VÀ XÂY DỰNG CƠ SỞ DỮ LIỆU MINIERP

> **Dự án:** MiniERP – Hệ thống ERP thu nhỏ (Bài tập lớn môn Nhập môn Tích hợp Hệ thống, PTIT)  
> **Chủ đề:** 08 – Tích hợp các phân hệ nghiệp vụ trong hệ thống ERP thu nhỏ  
> **Người thực hiện:** Thành viên 1 – Nhóm trưởng, Backend & System Integration Developer  
> **Nhánh Git:** `feature/backend`  
> **Thời gian:** 30/11/2026  
> **Trạng thái:** ✅ ĐÃ HOÀN THÀNH – SẴN SÀNG ĐỂ KIỂM TRA

---

## 1. Tổng quan nhiệm vụ
Trong Nhiệm vụ 02, nhóm trưởng đã thực hiện thiết kế chi tiết và triển khai hoàn chỉnh tầng lưu trữ dữ liệu (Data Layer) cho toàn bộ hệ thống MiniERP:
- Xây dựng 5 cơ sở dữ liệu SQLite độc lập cho 5 phân hệ với 9 bảng dữ liệu.
- Thiết lập đầy đủ các ràng buộc toàn vẹn: Khóa chính (PK), Khóa ngoại nội bộ (FK), CHECK constraints, UNIQUE constraints và Unique Partial Index.
- Chuẩn hóa kiểu tiền tệ thành `INTEGER` (VNĐ), thời gian theo chuẩn `ISO 8601 UTC`, và trạng thái theo Enum.
- Triển khai lớp quản lý kết nối an toàn với WAL mode, `PRAGMA foreign_keys = ON`, `PRAGMA busy_timeout = 5000` và cơ chế quản lý Transaction (tự động commit/rollback).
- Tích hợp FastAPI Lifespan để tự động khởi tạo database khi dịch vụ khởi động và cung cấp endpoint `/ready` kiểm tra trạng thái database thực tế.
- Xây dựng các script tiện ích `scripts/init_databases.py` và `scripts/seed_data.py` có tính Idempotent cao.
- Viết bộ kiểm thử kỹ thuật gồm 16 test case với Pytest và đã vượt qua 100%.

---

## 2. Kiến trúc cơ sở dữ liệu thực tế
Hệ thống tuân thủ nghiêm ngặt mô hình **Database per Service**:
- Mỗi phân hệ sở hữu độc quyền cơ sở dữ liệu của mình.
- Tuyệt đối không truy vấn chéo giữa các file `.db`.
- Khóa ngoại chỉ áp dụng giữa các bảng trong cùng một database (nội bộ).
- Quan hệ xuyên phân hệ được duy trì thông qua các mã định danh logic (`Logical Reference`) và sẽ được đồng bộ/xác thực thông qua REST API do Integration Service điều phối.

---

## 3. Danh sách database đã tạo
Tất cả database được lưu trữ tại `backend/data/` (đã được cấu hình bỏ qua trong `.gitignore`):

| STT | Phân hệ | Tên file Database | Đường dẫn thực tế | Trạng thái |
|:---:|---|---|---|:---:|
| 1 | Sales Service | `sales.db` | `backend/data/sales.db` | ✅ Đã khởi tạo |
| 2 | Inventory Service | `stock.db` | `backend/data/stock.db` | ✅ Đã khởi tạo |
| 3 | Invoice Service | `invoice.db` | `backend/data/invoice.db` | ✅ Đã khởi tạo |
| 4 | Payment Service | `payment.db` | `backend/data/payment.db` | ✅ Đã khởi tạo |
| 5 | Integration Service | `integration.db` | `backend/data/integration.db` | ✅ Đã khởi tạo |

---

## 4. Danh sách bảng dữ liệu
Hệ thống gồm 9 bảng dữ liệu:

| STT | Tên bảng | Database | Mục đích nghiệp vụ / Kỹ thuật |
|:---:|---|---|---|
| 1 | `customers` | `sales.db` | Hồ sơ khách hàng mua thiết bị điện tử |
| 2 | `orders` | `sales.db` | Đơn đặt hàng của khách hàng |
| 3 | `order_items` | `sales.db` | Chi tiết các mặt hàng trong đơn hàng |
| 4 | `products` | `stock.db` | Danh mục thiết bị điện tử và số lượng tồn kho |
| 5 | `stock_movements` | `stock.db` | Sổ cái biến động kho (nhập, xuất, hoàn, điều chỉnh) |
| 6 | `invoices` | `invoice.db` | Hóa đơn bán hàng phát sinh từ đơn hàng |
| 7 | `payments` | `payment.db` | Giao dịch thanh toán tài chính cho hóa đơn |
| 8 | `integration_logs`| `integration.db` | Nhật ký truy vết giao tiếp API giữa các phân hệ |
| 9 | `workflow_states` | `integration.db` | Trạng thái điều phối quy trình tích hợp (Saga State) |

---

## 5. Thiết kế chi tiết schema

### 5.1. `sales.db`
- **`customers`**: `customer_id` (PK, TEXT), `name` (NOT NULL), `phone`, `email`, `address`, `is_active` (INTEGER CHECK in (0, 1)), `created_at`, `updated_at`.
- **`orders`**: `order_id` (PK, TEXT), `customer_id` (FK -> `customers`), `total_amount` (INTEGER >= 0), `status` (CHECK IN ('PENDING', 'PROCESSING', 'CONFIRMED', 'REJECTED', 'CANCELLED', 'COMPLETED', 'FAILED')), `note`, `created_at`, `updated_at`.
- **`order_items`**: `item_id` (PK AUTOINCREMENT), `order_id` (FK -> `orders` ON DELETE CASCADE), `product_id` (TEXT), `product_name` (TEXT snapshot), `quantity` (INTEGER > 0), `unit_price` (INTEGER >= 0), `subtotal` (INTEGER >= 0 AND subtotal = quantity * unit_price), `created_at`.

### 5.2. `stock.db`
- **`products`**: `product_id` (PK, TEXT), `sku` (UNIQUE NOT NULL), `name` (NOT NULL), `category`, `description`, `price` (INTEGER >= 0), `stock_quantity` (INTEGER >= 0), `unit`, `image_url`, `is_active` (CHECK in (0, 1)), `created_at`, `updated_at`.
- **`stock_movements`**: `movement_id` (PK, TEXT), `operation_id` (UNIQUE NOT NULL), `product_id` (FK -> `products`), `order_id` (Ref logic), `movement_type` (CHECK IN ('IMPORT', 'EXPORT', 'RESTORE', 'ADJUSTMENT')), `quantity` (INTEGER > 0), `stock_before` (INTEGER >= 0), `stock_after` (INTEGER >= 0), `reason`, `created_at`.

### 5.3. `invoice.db`
- **`invoices`**: `invoice_id` (PK, TEXT), `order_id` (UNIQUE NOT NULL), `customer_id` (Ref logic), `total_amount` (INTEGER >= 0), `payment_status` (CHECK IN ('UNPAID', 'PAID')), `invoice_status` (CHECK IN ('ACTIVE', 'CANCELLED')), `issued_at`, `paid_at`, `created_at`, `updated_at`.

### 5.4. `payment.db`
- **`payments`**: `payment_id` (PK, TEXT), `transaction_code` (UNIQUE NOT NULL), `invoice_id` (Ref logic), `order_id` (Ref logic), `amount` (INTEGER > 0), `payment_method` (CHECK IN ('CASH', 'BANK_TRANSFER')), `status` (CHECK IN ('PENDING', 'SUCCESS', 'FAILED')), `failure_reason`, `confirmed_at`, `created_at`, `updated_at`.

### 5.5. `integration.db`
- **`integration_logs`**: `log_id` (PK, TEXT), `correlation_id` (TEXT), `order_id`, `invoice_id`, `source_service`, `target_service`, `operation`, `http_method`, `endpoint`, `request_payload`, `response_payload`, `http_status`, `duration_ms` (INTEGER >= 0), `status` (CHECK IN ('SUCCESS', 'FAILED', 'TIMEOUT')), `error_message`, `created_at`.
- **`workflow_states`**: `workflow_id` (PK, TEXT), `correlation_id` (UNIQUE NOT NULL), `order_id`, `invoice_id`, `workflow_type`, `current_step`, `status` (CHECK IN ('PENDING', 'RUNNING', 'COMPLETED', 'FAILED', 'COMPENSATING', 'COMPENSATED')), `retry_count` (INTEGER >= 0), `last_error`, `created_at`, `updated_at`.

---

## 6. Các constraint và index đặc biệt

### Constraints:
1. **Chống tồn kho âm:** `CHECK (stock_quantity >= 0)`.
2. **Chống giá âm:** `CHECK (price >= 0)`, `CHECK (unit_price >= 0)`.
3. **Bảo đảm số lượng đặt hàng dương:** `CHECK (quantity > 0)`.
4. **Bảo đảm thành tiền dòng sản phẩm chuẩn xác:** `CHECK (subtotal >= 0 AND subtotal = quantity * unit_price)`.
5. **Ràng buộc logic hóa đơn thanh toán:** `CHECK ((payment_status = 'PAID' AND paid_at IS NOT NULL) OR (payment_status != 'PAID'))`.
6. **Ràng buộc hóa đơn hủy không được PAID:** `CHECK (NOT (invoice_status = 'CANCELLED' AND payment_status = 'PAID'))`.
7. **Ràng buộc giao dịch thanh toán thành công phải có thời điểm xác nhận:** `CHECK ((status = 'SUCCESS' AND confirmed_at IS NOT NULL) OR (status != 'SUCCESS'))`.
8. **Chống xóa khách hàng đã có đơn hàng:** `ON DELETE RESTRICT` trên `orders.customer_id`.

### Indexes:
- **Tối ưu truy vấn:** Đã tạo 22 index trên các trường thường xuyên tìm kiếm và join (`customer_id`, `order_id`, `invoice_id`, `product_id`, `status`, `created_at`, `correlation_id`).
- **Unique Partial Index bảo đảm quy tắc 1 hóa đơn chỉ có tối đa 1 thanh toán thành công:**
  ```sql
  CREATE UNIQUE INDEX IF NOT EXISTS uq_payments_invoice_success 
  ON payments (invoice_id) WHERE status = 'SUCCESS';
  ```

---

## 7. Cơ chế kết nối, transaction và rollback
- Triển khai trong module `backend/common/database_utils.py`.
- Mỗi kết nối được tự động kích hoạt:
  - `PRAGMA foreign_keys = ON;` (đảm bảo tính toàn vẹn khóa ngoại SQLite).
  - `PRAGMA journal_mode = WAL;` (Write-Ahead Logging giúp tăng hiệu năng đọc/ghi đồng thời).
  - `PRAGMA busy_timeout = 5000;` (chờ tối đa 5000ms tránh lỗi `database is locked`).
- Context manager `transaction(conn)` bảo đảm:
  - Tự động `commit()` khi hoàn thành khối lệnh.
  - Tự động `rollback()` khi phát sinh bất kỳ ngoại lệ nào.

---

## 8. Kết quả khởi tạo dữ liệu mẫu (Seeding)
Thực thi lệnh: `python scripts/seed_data.py`
- **Khách hàng (5 bản ghi):**
  - `KH001` – Nguyễn Văn An (0912345678)
  - `KH002` – Trần Thị Bình (0987654321)
  - `KH003` – Lê Hoàng Cường (0905123456)
  - `KH004` – Phạm Minh Dũng (0934567890)
  - `KH005` – Hoàng Thu Em (0971234567)
- **Sản phẩm (10 mặt hàng thiết bị điện tử):**
  - `SP001` – Chuột không dây Logitech (250.000 VNĐ, tồn kho: 50)
  - `SP002` – Bàn phím cơ (850.000 VNĐ, tồn kho: 30)
  - `SP003` – Tai nghe Bluetooth (450.000 VNĐ, tồn kho: 25)
  - `SP004` – Màn hình 24 inch (3.200.000 VNĐ, tồn kho: 15)
  - `SP005` – Webcam Full HD (650.000 VNĐ, tồn kho: 20)
  - `SP006` – USB 64GB (150.000 VNĐ, tồn kho: 100)
  - `SP007` – SSD 512GB (1.100.000 VNĐ, tồn kho: 40)
  - `SP008` – Hub USB-C (350.000 VNĐ, tồn kho: 35)
  - `SP009` – Cáp HDMI (120.000 VNĐ, tồn kho: 0 – hết hàng phục vụ test)
  - `SP010` – Loa máy tính (550.000 VNĐ, tồn kho: 5 – tồn kho thấp phục vụ test)
- **Kiểm tra tính Idempotent:** Khi chạy lại lần thứ hai, script phát hiện dữ liệu đã tồn tại và tự động bỏ qua (`Thêm mới: 0 | Bỏ qua: 5 khách hàng & 10 sản phẩm`), không ghi đè số lượng tồn kho đã bị biến động.

---

## 9. Kết quả kiểm thử thực tế (Pytest)
Chạy bộ kiểm thử: `.venv/bin/pytest tests/unit/test_database.py -v`

```text
============================= test session starts ==============================
rootdir: /Users/nguyenquangdat/Nhom7-THHT, configfile: pytest.ini
collected 16 items

tests/unit/test_database.py::test_01_create_five_databases PASSED        [  6%]
tests/unit/test_database.py::test_02_create_all_nine_tables PASSED       [ 12%]
tests/unit/test_database.py::test_03_init_db_idempotent PASSED           [ 18%]
tests/unit/test_database.py::test_04_reject_negative_stock PASSED        [ 25%]
tests/unit/test_database.py::test_05_reject_negative_price PASSED        [ 31%]
tests/unit/test_database.py::test_06_reject_zero_or_negative_order_quantity PASSED [ 37%]
tests/unit/test_database.py::test_07_reject_invalid_subtotal PASSED      [ 43%]
tests/unit/test_database.py::test_08_reject_duplicate_order_id PASSED    [ 50%]
tests/unit/test_database.py::test_09_reject_multiple_invoices_per_order PASSED [ 56%]
tests/unit/test_database.py::test_10_reject_duplicate_transaction_code PASSED [ 62%]
tests/unit/test_database.py::test_11_reject_multiple_success_payments_per_invoice PASSED [ 68%]
tests/unit/test_database.py::test_12_internal_foreign_keys PASSED        [ 75%]
tests/unit/test_database.py::test_13_reject_invalid_status_values PASSED [ 81%]
tests/unit/test_database.py::test_14_transaction_rollback_on_error PASSED [ 87%]
tests/unit/test_database.py::test_15_seed_data_does_not_reset_modified_stock PASSED [ 93%]
tests/unit/test_database.py::test_16_services_ready_endpoint PASSED      [100%]

======================== 16 passed, 1 warning in 0.30s =========================
```
**Kết luận:** 16/16 bài kiểm thử kỹ thuật đạt 100%.

---

## 10. Danh sách file đã tạo hoặc chỉnh sửa
1. **Module dùng chung:**
   - `backend/common/constants.py`: Bổ sung tên DB chuẩn và các Enum trạng thái nghiệp vụ.
   - `backend/common/database_utils.py` (Mới): Lớp tiện ích quản lý kết nối, WAL, PRAGMA và transaction.
2. **Cấu hình & Schema 5 dịch vụ:**
   - `backend/inventory_service/config.py`: Đổi tên file database thành `stock.db`.
   - `backend/sales_service/models.py` & `database.py`: Schema `customers`, `orders`, `order_items`.
   - `backend/inventory_service/models.py` & `database.py`: Schema `products`, `stock_movements`.
   - `backend/invoice_service/models.py` & `database.py`: Schema `invoices`.
   - `backend/payment_service/models.py` & `database.py`: Schema `payments` & unique partial index.
   - `backend/integration_service/models.py` & `database.py`: Schema `integration_logs`, `workflow_states`.
3. **Cập nhật FastAPI main:**
   - `backend/sales_service/main.py`: Lifespan init_db + endpoint `/ready`.
   - `backend/inventory_service/main.py`: Lifespan init_db + endpoint `/ready`.
   - `backend/invoice_service/main.py`: Lifespan init_db + endpoint `/ready`.
   - `backend/payment_service/main.py`: Lifespan init_db + endpoint `/ready`.
   - `backend/integration_service/main.py`: Lifespan init_db + endpoint `/ready`.
4. **Scripts:**
   - `scripts/init_databases.py` (Mới): Khởi tạo 5 database độc lập.
   - `scripts/seed_data.py` (Mới): Nạp 5 khách hàng và 10 sản phẩm mẫu an toàn.
5. **Kiểm thử & Cấu hình:**
   - `tests/unit/test_database.py` (Mới): 16 test case kiểm tra tầng dữ liệu.
   - `pytest.ini` (Mới): Cấu hình PYTHONPATH và asyncio cho pytest.
6. **Tài liệu dự án:**
   - `docs/database_design.md`: Cập nhật chi tiết mô hình, ERD Mermaid, cơ chế transaction.
   - `docs/data_dictionary.md` (Mới): Từ điển dữ liệu 9 bảng.
   - `docs/database_setup.md` (Mới): Hướng dẫn thiết lập, vận hành và backup CSDL.
   - `docs/bao_cao_nhiem_vu_02.md` (Mới): Báo cáo hoàn thành Nhiệm vụ 02.

---

## 11. Hướng dẫn chạy database và seed dữ liệu

```bash
# 1. Kích hoạt môi trường ảo
source .venv/bin/activate        # macOS/Linux
.venv\Scripts\activate           # Windows

# 2. Khởi tạo 5 database
python scripts/init_databases.py

# 3. Nạp dữ liệu mẫu
python scripts/seed_data.py

# 4. Chạy kiểm thử kỹ thuật
pytest tests/unit/test_database.py -v

# 5. Khởi động toàn bộ hệ thống
python start.py
```

---

## 12. Các lỗi và hạn chế còn tồn tại
- Database chưa có dữ liệu giao dịch thực tế (chưa có đơn hàng, hóa đơn, thanh toán hay log tích hợp thực tế) vì logic nghiệp vụ thuộc các nhiệm vụ tiếp theo.
- Hiện tại chưa triển khai các API nghiệp vụ CRUD (sẽ triển khai từ Nhiệm vụ 03).

---

## 13. Trạng thái Git
- Đang đứng trên nhánh: **`feature/backend`**.
- Không chỉnh sửa thư mục `frontend/`.
- Chưa thực hiện commit hoặc push lên GitHub (theo đúng quy định mục 17).

---

## 14. Nội dung commit đề xuất bằng tiếng Việt
Khi được chấp thuận, lệnh commit sẽ thực hiện như sau:

```bash
git add .
git commit -m "Hoàn thiện thiết kế và khởi tạo cơ sở dữ liệu cho hệ thống MiniERP" \
  -m "Nội dung hoàn thành:
- Triển khai 5 cơ sở dữ liệu SQLite độc lập cho 5 phân hệ theo mô hình Database per Service.
- Xây dựng 9 bảng dữ liệu với đầy đủ khóa chính, khóa ngoại, CHECK constraints và indexes.
- Cấu hình an toàn với PRAGMA foreign_keys, WAL mode và busy_timeout.
- Tích hợp FastAPI Lifespan khởi tạo database và bổ sung endpoint /ready.
- Xây dựng script init_databases.py và seed_data.py với 5 khách hàng và 10 sản phẩm mẫu.
- Viết 16 bài kiểm thử kỹ thuật Pytest đạt 100% pass.
- Hoàn thiện tài liệu database_design, data_dictionary và database_setup."
```

---

## 15. Đề xuất nhiệm vụ tiếp theo
**Nhiệm vụ 03 – Thiết kế API Contract chi tiết và Triển khai Phân hệ Sales & Inventory:**
1. Thống nhất chi tiết API Contract cho các phân hệ.
2. Xây dựng Pydantic Schemas, Routes và Services cho Sales Service (`customers`, `orders`).
3. Xây dựng Pydantic Schemas, Routes và Services cho Inventory Service (`products`, `stock_check`, `stock_export`).
4. Viết unit test và Postman collection cho các API này.
