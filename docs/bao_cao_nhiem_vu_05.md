# BÁO CÁO HOÀN THÀNH NHIỆM VỤ 05 – XÂY DỰNG VÀ HOÀN THIỆN INVENTORY SERVICE CHO HỆ THỐNG MINIERP

> **Dự án:** MiniERP – Hệ thống ERP thu nhỏ (Bài tập lớn môn Nhập môn Tích hợp Hệ thống, PTIT)  
> **Chủ đề:** 08 – Tích hợp các phân hệ nghiệp vụ trong hệ thống ERP thu nhỏ  
> **Người thực hiện:** Thành viên 1 – Nhóm trưởng, Backend & System Integration Developer  
> **Nhánh Git:** `feature/backend`  
> **Thời gian:** 30/11/2026  
> **Trạng thái:** ✅ ĐÃ HOÀN THÀNH – SẴN SÀNG ĐỂ KIỂM TRA

---

## 1. Tổng quan kết quả thực hiện
Trong Nhiệm vụ 05, phân hệ **Inventory Service** (Port `8002`, cơ sở dữ liệu `stock.db`) đã được triển khai hoàn chỉnh với trọng tâm là tính toàn vẹn tồn kho, khả năng chống bán vượt tồn kho và tính nguyên tử khi xuất/hoàn kho nhiều sản phẩm:
- Xây dựng đầy đủ tầng Repository (`repositories.py`), tầng Nghiệp vụ (`services.py`), tầng HTTP Routes (`routes.py`) và Exception Handlers chuẩn hóa.
- Hoàn thiện **11 Internal REST API** quản lý sản phẩm, kiểm tra tồn kho, nhập kho, xuất kho nguyên tử, hoàn kho bù trừ Saga, tra cứu lịch sử biến động và thống kê kho.
- Triển khai cơ chế `BEGIN IMMEDIATE` trong `database_utils.py` kết hợp câu lệnh `UPDATE ... WHERE is_active = 1 AND stock_quantity >= ?` và `operation_id` để chống bán vượt tồn kho và chống xử lý lặp dưới tải đồng thời.
- Vượt qua **67/67 bài kiểm thử Pytest** (bao gồm 12 test mới cho Inventory Service và cả 6 kịch bản đồng thời bắt buộc).

---

## 2. Kiến trúc Inventory Service thực tế
```text
backend/inventory_service/
├── __init__.py       # Đánh dấu package
├── main.py           # Khởi tạo FastAPI, lifespan init_db(), exception handlers, /, /health, /ready
├── config.py         # Đọc biến môi trường (port 8002, đường dẫn stock.db)
├── database.py       # Quản lý kết nối sqlite3 tới stock.db và init_db()
├── models.py         # DDL Schema (products, stock_movements) và Dataclasses
├── schemas.py        # Pydantic Schemas (extra="forbid" trên ProductUpdate)
├── repositories.py   # Truy vấn SQL tham số hóa (ProductRepository, StockMovementRepository)
├── services.py       # Nghiệp vụ kho, BEGIN IMMEDIATE, kiểm soát tồn kho & idempotency
├── routes.py         # 11 Internal API endpoints (/internal/products..., /internal/stock...)
└── README.md         # Tài liệu riêng của Inventory Service
```

---

## 3. Các chức năng quản lý sản phẩm
- **Danh sách & Lọc (`GET /internal/products`):** Phân trang SQL, tìm kiếm theo `product_id`, `sku`, `name`; lọc theo `category`, `is_active` và `stock_status` (`IN_STOCK` > 5, `LOW_STOCK` 1..5, `OUT_OF_STOCK` = 0). Ngưỡng mặc định `LOW_STOCK_THRESHOLD = 5`.
- **Chi tiết (`GET /internal/products/{product_id}`):** Trả về thông tin kèm `stock_status` tính động; trả `404 PRODUCT_NOT_FOUND` nếu không có.
- **Tạo mới (`POST /internal/products`):** Tự sinh mã `SP-<UUID8>`, kiểm tra trùng SKU (`409 DUPLICATE_SKU`). Nếu `stock_quantity > 0`, tự động ghi 1 bản ghi `stock_movements` loại `IMPORT` trong cùng transaction.
- **Cập nhật (`PATCH /internal/products/{product_id}`):** Sử dụng `ConfigDict(extra="forbid")` chặn hoàn toàn việc sửa `stock_quantity` qua API thông tin sản phẩm (`422 VALIDATION_ERROR`).

---

## 4. Danh sách Internal API đã triển khai

| STT | Method | Đường dẫn | Chức năng | HTTP Status |
|:---:|:---:|---|---|:---:|
| 1 | GET | `/internal/products` | Danh mục sản phẩm phân trang & lọc | 200 |
| 2 | POST | `/internal/products` | Thêm sản phẩm mới | 201, 409, 422 |
| 3 | GET | `/internal/products/{product_id}` | Chi tiết sản phẩm | 200, 404 |
| 4 | PATCH | `/internal/products/{product_id}` | Cập nhật thông tin sản phẩm | 200, 404, 409, 422 |
| 5 | GET | `/internal/stock/summary` | Thống kê kho hàng | 200 |
| 6 | POST | `/internal/stock/check` | Kiểm tra khả năng đáp ứng tồn kho | 200, 404 |
| 7 | POST | `/internal/stock/import` | Nhập kho (Idempotent) | 200, 400, 404, 409 |
| 8 | POST | `/internal/stock/export` | Xuất kho nguyên tử nhiều sản phẩm | 200, 400, 404, 409 |
| 9 | POST | `/internal/stock/restore` | Hoàn kho bù trừ Saga | 200, 400, 404, 409 |
| 10 | GET | `/internal/stock/movements` | Tra cứu lịch sử biến động kho | 200 |
| 11 | GET | `/internal/stock/operations/{operation_id}` | Tra cứu kết quả theo `operation_id` | 200, 404 |

---

## 5. Nghiệp vụ kiểm tra tồn kho
- `POST /internal/stock/check` là thao tác chỉ đọc: không thay đổi tồn kho, không ghi `stock_movements`.
- Tự động gộp tổng số lượng yêu cầu nếu request chứa nhiều dòng trùng `product_id`.
- Trả về `product_name`, `unit_price`, `requested_quantity`, `available_quantity`, `is_active`, `is_sufficient` để Integration Service làm dữ liệu snapshot khi tạo đơn hàng.

---

## 6. Nghiệp vụ nhập kho
- Kiểm tra `operation_id` idempotent, kiểm tra sản phẩm tồn tại và đang hoạt động, kiểm tra không tràn `SQLITE_MAX_INT`.
- Cộng tồn kho `stock_after = stock_before + quantity` và ghi `stock_movements` loại `IMPORT` trong cùng 1 transaction `BEGIN IMMEDIATE`.

---

## 7. Nghiệp vụ xuất kho
- Xuất kho 1 hoặc nhiều sản phẩm trong cùng 1 transaction `BEGIN IMMEDIATE`.
- Nếu bất kỳ sản phẩm nào không tồn tại, ngừng kinh doanh hoặc không đủ tồn kho (`INSUFFICIENT_STOCK`), toàn bộ transaction bị rollback — không trừ kho bất kỳ sản phẩm nào và không ghi nhận `stock_movements`.

---

## 8. Nghiệp vụ hoàn kho và bù trừ
- Hoàn kho là một giao dịch `RESTORE` mới (`stock_after = current_stock + restore_quantity`), không sửa hoặc xóa lịch sử `EXPORT` ban đầu.
- Đối chiếu trực tiếp trên `stock_movements` theo `(order_id, product_id)`: từ chối nếu chưa từng xuất kho (`total_exported == 0`) hoặc số lượng hoàn vượt quá phần chưa hoàn (`total_restored + quantity > total_exported`) với mã lỗi `INVALID_RESTORE_REQUEST`.

---

## 9. Quản lý lịch sử biến động kho
- Ghi nhận đầy đủ `movement_id`, `operation_id`, `product_id`, `order_id`, `movement_type`, `quantity`, `stock_before`, `stock_after`, `reason`, `created_at`.
- Cho phép lọc theo `product_id`, `order_id`, `operation_id`, `movement_type`, `from_date`, `to_date` và phân trang.

---

## 10. Cơ chế transaction và rollback
- Bổ sung `immediate_transaction(conn)` trong `backend/common/database_utils.py` thực thi `BEGIN IMMEDIATE;` trước mọi thao tác ghi tồn kho.
- Khi có bất kỳ ngoại lệ nào xảy ra (kể cả lỗi giữa chừng khi ghi dòng `stock_movements` thứ 2), `conn.rollback()` khôi phục nguyên trạng dữ liệu trước đó.

---

## 11. Cơ chế chống bán vượt tồn kho
- Kết hợp `BEGIN IMMEDIATE` với câu lệnh SQL cập nhật có điều kiện:
  ```sql
  UPDATE products
  SET stock_quantity = stock_quantity - ?, updated_at = ?
  WHERE product_id = ? AND is_active = 1 AND stock_quantity >= ?;
  ```
- Kiểm tra `cursor.rowcount == 1`; nếu bằng `0`, raise `InsufficientStockException` và rollback toàn bộ.

---

## 12. Cơ chế xử lý request đồng thời
- Đã kiểm chứng thành công toàn bộ **6 kịch bản đồng thời** bằng `ThreadPoolExecutor` trên các kết nối độc lập:
  1. Hai request đồng thời xuất vượt tồn kho (tồn=5, 2 luồng xuất 4) → chỉ 1 thành công, tồn cuối=1.
  2. Hai request đồng thời trùng `operation_id` → chỉ trừ kho 1 lần (`50 → 47`).
  3. Cùng `operation_id` nhưng đổi số lượng → từ chối với `409 IDEMPOTENCY_CONFLICT`.
  4. Tra cứu kết quả và thử lại sau khởi động lại → bền vững trên SQLite, không trừ lần 2.
  5. Hai request hoàn kho đồng thời cho cùng đơn hàng → chỉ 1 thành công, tổng hoàn không vượt số xuất.
  6. Request nhiều sản phẩm gửi lại đổi danh sách/số lượng → phát hiện xung đột `IDEMPOTENCY_CONFLICT`.

---

## 13. Cơ chế chống xử lý lặp
- Lưu bền vững trên đĩa thông qua `stock_movements.operation_id` (`UNIQUE NOT NULL`).
- Với thao tác nhiều sản phẩm, sử dụng mã dòng ổn định `<operation_id>::<idx>:<product_id>` và truy vấn gom nhóm theo tiền tố `<operation_id>::%` để đối chiếu toàn bộ nội dung request ban đầu mà không cần bỏ `UNIQUE constraint`.

---

## 14. Kết quả kiểm thử kỹ thuật
Chạy toàn bộ bộ kiểm thử `.venv/bin/pytest tests/ -v`:
- `tests/unit/test_database.py`: **16/16 PASSED** (NV02).
- `tests/unit/test_schemas.py`: **23/23 PASSED** (NV03).
- `tests/unit/test_sales_service.py`: **13/13 PASSED** (NV04).
- `tests/integration/test_sales_api.py`: **3/3 PASSED** (NV04).
- `tests/unit/test_inventory_service.py`: **10/10 PASSED** (bao gồm toàn bộ 6 kịch bản đồng thời).
- `tests/integration/test_inventory_api.py`: **2/2 PASSED** (TestClient E2E, validation, ErrorResponse, OpenAPI).
- **Tổng cộng:** **67/67 PASSED** trong `0.72s`.

---

## 15. Kết quả kiểm tra API thực tế
Khởi động Inventory Service độc lập trên port `8002` với thư mục thử nghiệm riêng (`/tmp/minierp_nv05_live`, không chạm `backend/data/stock.db`):
- `GET /`, `/health`, `/ready`, `/docs` → `200 OK`.
- Tạo sản phẩm test tồn kho `50`:
  - Xuất kho `3` → `50 → 47`.
  - Thử lại cùng `operation_id` → Idempotent replay, tồn kho vẫn là `47`.
  - Hoàn kho `3` → `47 → 50`.
  - Thử hoàn kho lần 2 → `400 INVALID_RESTORE_REQUEST`, tồn kho giữ `50`.
  - Yêu cầu xuất `60` → `400 INSUFFICIENT_STOCK`, tồn kho giữ `50`.
- Khởi động toàn bộ hệ thống bằng `python start.py`: 5 Backend (`8000`–`8004`) và Frontend (`3000`) đều sẵn sàng (`/ready` HTTP 200) và dừng sạch sẽ khi nhận `Ctrl+C`.

---

## 16. Kết quả đối chiếu API Contract
- Khớp hoàn toàn với `docs/internal_api_contract.md` và `docs/openapi/inventory_internal.yaml`.
- Đã bổ sung 3 mã lỗi vào `backend/common/constants.py` và `docs/error_codes.md`: `DUPLICATE_SKU` (409), `OPERATION_NOT_FOUND` (404), `INVALID_RESTORE_REQUEST` (400).

---

## 17. Danh sách file đã tạo hoặc chỉnh sửa
- **Common:** `backend/common/constants.py`, `backend/common/database_utils.py`, `backend/common/exceptions.py`.
- **Inventory Service:** `backend/inventory_service/schemas.py`, `repositories.py` (mới), `services.py`, `routes.py`, `main.py`, `README.md`.
- **Kiểm thử:** `tests/unit/test_inventory_service.py` (mới), `tests/integration/test_inventory_api.py` (mới).
- **Tài liệu & Postman:** `docs/error_codes.md`, `docs/internal_api_contract.md`, `docs/openapi/inventory_internal.yaml`, `postman/MiniERP_API.postman_collection.json`, `docs/bao_cao_nhiem_vu_05.md` (mới).

---

## 18. Các lỗi, hạn chế và blocker còn tồn tại
- Nghiệp vụ `ADJUSTMENT` (kiểm kê điều chỉnh tồn kho thủ công) chưa được triển khai vì chưa nằm trong hợp đồng API hiện tại.
- Chưa có cơ chế giữ hàng dài hạn (Soft Reservation) — đúng với phạm vi đã thống nhất là trừ tồn kho nguyên tử khi tạo đơn.

---

## 19. Các thay đổi schema được đề xuất (nếu có)
- Hiện tại schema `products` và `stock_movements` từ NV02 đã đáp ứng đầy đủ thông qua kỹ thuật tiền tố `operation_id` và `BEGIN IMMEDIATE`, **không cần thay đổi schema bắt buộc** trong giai đoạn này.
- *(Đề xuất tùy chọn cho tương lai)*: Nếu sau này muốn hỗ trợ metadata phức tạp cho mỗi batch xuất kho, có thể bổ sung thêm bảng `stock_operations(operation_id PK, request_hash, status, response_json)` để chuẩn hóa hơn nữa việc lưu vết request nhiều dòng.

---

## 20. Trạng thái Git
- Nhánh hiện tại: `feature/backend`.
- Không chỉnh sửa `frontend/`.
- Không commit file `.db`, `.env`, `.venv`.
- Chưa thực hiện commit hay push lên GitHub.

---

## 21. Nội dung commit đề xuất bằng tiếng Việt
```bash
git add .
git commit -m "Hoàn thiện phân hệ quản lý kho hàng Inventory Service" \
  -m "Nội dung hoàn thành:
- Bổ sung immediate_transaction (BEGIN IMMEDIATE) trong common/database_utils.py và các mã lỗi kho.
- Xây dựng Repository Layer (repositories.py) với câu lệnh cập nhật tồn kho có điều kiện chống bán vượt tồn.
- Triển khai Services Layer (services.py): quản lý sản phẩm, kiểm tra tồn kho, nhập kho, xuất kho nguyên tử và hoàn kho Saga.
- Hoàn thiện 11 Internal REST API trong routes.py và tích hợp vào main.py (port 8002).
- Viết 12 unit/integration test bao quát cả 6 kịch bản đồng thời và idempotency; đạt 67/67 test Pytest.
- Cập nhật OpenAPI, Postman Collection, error_codes.md và tài liệu Inventory Service."
```

---

## 22. Đề xuất nhiệm vụ tiếp theo
**Nhiệm vụ 06 – Xây dựng và Hoàn thiện Invoice Service (Port 8003, `invoice.db`):**
1. Triển khai Repository, Service và Internal API tạo hóa đơn (`POST /internal/invoices`), tra cứu hóa đơn và cập nhật trạng thái thanh toán (`UNPAID -> PAID`).
2. Bảo đảm ràng buộc mỗi đơn hàng chỉ có tối đa 1 hóa đơn, hóa đơn `PAID` bắt buộc có `paid_at` và hóa đơn `CANCELLED` không thể chuyển sang `PAID`.
3. Viết bộ kiểm thử kỹ thuật cho Invoice Service.
