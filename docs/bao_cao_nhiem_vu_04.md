# BÁO CÁO HOÀN THÀNH NHIỆM VỤ 04 – XÂY DỰNG VÀ HOÀN THIỆN SALES SERVICE CHO HỆ THỐNG MINIERP

> **Dự án:** MiniERP – Hệ thống ERP thu nhỏ (Bài tập lớn môn Nhập môn Tích hợp Hệ thống, PTIT)  
> **Chủ đề:** 08 – Tích hợp các phân hệ nghiệp vụ trong hệ thống ERP thu nhỏ  
> **Người thực hiện:** Thành viên 1 – Nhóm trưởng, Backend & System Integration Developer  
> **Nhánh Git:** `feature/backend`  
> **Thời gian:** 30/11/2026  
> **Trạng thái:** ✅ ĐÃ HOÀN THÀNH – SẴN SÀNG ĐỂ KIỂM TRA

---

## 1. Tổng quan kết quả
Trong Nhiệm vụ 04, phân hệ **Sales Service** (Port `8001`, cơ sở dữ liệu `sales.db`) đã được triển khai hoàn chỉnh theo đúng kiến trúc phân lớp, tuân thủ API Contract và các ràng buộc dữ liệu:
- Xây dựng đầy đủ tầng Repository (`repositories.py`), tầng Nghiệp vụ (`services.py`), tầng HTTP Routes (`routes.py`) và tích hợp Exception Handlers chuẩn hóa (`backend/common/exceptions.py`).
- Hoàn thiện 9 Internal REST API quản lý khách hàng, đơn hàng, trạng thái đơn hàng và thống kê bán hàng.
- Bảo đảm tính nguyên tử khi lưu `orders` và `order_items` trong 1 transaction, tự động tính toán tiền tệ bằng số nguyên VNĐ, kiểm soát chặt chẽ sơ đồ chuyển trạng thái và chống tạo đơn hàng trùng lặp (Idempotency) ngay ở tầng database.
- Kiểm thử thành công **55/55 bài test Pytest** (39 test cũ + 16 test mới cho Sales Service) và kiểm tra chạy thực tế độc lập trên cổng `8001` cũng như khởi động toàn hệ thống qua `start.py`.

---

## 2. Kiến trúc Sales Service thực tế
```text
backend/sales_service/
├── __init__.py       # Đánh dấu package
├── main.py           # Khởi tạo FastAPI, lifespan init_db(), exception handlers, /, /health, /ready
├── config.py         # Đọc biến môi trường (port 8001, đường dẫn sales.db)
├── database.py       # Quản lý kết nối sqlite3 tới sales.db và init_db()
├── models.py         # DDL Schema (customers, orders, order_items) và Dataclasses
├── schemas.py        # Pydantic validation (Customer, InternalOrder, OrderStatusUpdate, Summary)
├── repositories.py   # Truy vấn SQL tham số hóa (CustomerRepository, OrderRepository)
├── services.py       # Nghiệp vụ bán hàng, transaction, chuyển trạng thái, idempotency
├── routes.py         # 9 Internal API endpoints (/internal/customers..., /internal/orders...)
└── README.md         # Tài liệu riêng của Sales Service
```
Sales Service chỉ truy cập duy nhất `sales.db`, không gọi hoặc truy vấn trực tiếp database của các phân hệ khác.

---

## 3. Các chức năng quản lý khách hàng
- **Danh sách & Tìm kiếm (`GET /internal/customers`):** Phân trang trực tiếp bằng SQL (`LIMIT ? OFFSET ?`), tìm kiếm theo `customer_id`, `name`, `phone`, lọc theo `is_active`.
- **Chi tiết (`GET /internal/customers/{customer_id}`):** Trả về thông tin khách hàng hoặc lỗi `404 CUSTOMER_NOT_FOUND`.
- **Tạo mới (`POST /internal/customers`):** Tự sinh mã `KH-<UUID8>` an toàn khi đồng thời (không dùng `COUNT(*)+1`), từ chối tên rỗng hoặc chỉ chứa khoảng trắng.
- **Cập nhật (`PATCH /internal/customers/{customer_id}`):** Sử dụng `exclude_unset=True` phân biệt trường không gửi với trường gửi `NULL`, không cho sửa `customer_id`, hỗ trợ ngừng hoạt động (`is_active = 0`), cập nhật `updated_at`.

---

## 4. Các chức năng quản lý đơn hàng
- Kiểm tra khách hàng tồn tại (`404 CUSTOMER_NOT_FOUND`) và đang hoạt động (`400 CUSTOMER_INACTIVE`).
- Kiểm tra danh sách sản phẩm không rỗng, không trùng lặp `product_id` trong cùng một đơn, `quantity >= 1`, `unit_price >= 0`.
- Lưu snapshot `product_name` và `unit_price` từ dữ liệu Internal Request (do Integration Service lấy từ Inventory Service).
- Tra cứu chi tiết đơn hàng trả về đầy đủ thông tin đơn, thông tin tóm tắt `customer` và danh sách `order_items`.
- Cung cấp thống kê `GET /internal/orders/summary`: tổng số đơn, số đơn theo từng trạng thái, tổng giá trị đơn hàng hợp lệ (`CONFIRMED + COMPLETED`) — tách bạch rõ không phải doanh thu thực thu.

---

## 5. Danh sách Internal API đã triển khai

| STT | Method | Đường dẫn | Chức năng | HTTP Status |
|:---:|:---:|---|---|:---:|
| 1 | GET | `/internal/customers` | Danh sách khách hàng phân trang | 200 |
| 2 | POST | `/internal/customers` | Tạo khách hàng mới | 201 |
| 3 | GET | `/internal/customers/{customer_id}` | Chi tiết khách hàng | 200, 404 |
| 4 | PATCH | `/internal/customers/{customer_id}` | Cập nhật khách hàng | 200, 404 |
| 5 | GET | `/internal/orders/summary` | Thống kê bán hàng | 200 |
| 6 | GET | `/internal/orders` | Danh sách đơn hàng phân trang & lọc | 200 |
| 7 | POST | `/internal/orders` | Tạo đơn hàng nội bộ (Idempotent) | 201, 200, 400, 404, 409 |
| 8 | GET | `/internal/orders/{order_id}` | Chi tiết đơn hàng | 200, 404 |
| 9 | PATCH | `/internal/orders/{order_id}/status` | Chuyển trạng thái đơn hàng | 200, 404, 409 |

---

## 6. Kết quả tính toán giá trị đơn hàng
- Backend tự tính `subtotal = quantity * unit_price` cho từng dòng và `total_amount = sum(subtotal)`.
- Toàn bộ tiền tệ sử dụng kiểu `INTEGER` đơn vị VNĐ (không dùng `FLOAT`).
- Kiểm tra giới hạn số nguyên 64-bit SQLite (`SQLITE_MAX_INT = 9,223,372,036,854,775,807`) để ngăn chặn lỗi tràn số.

---

## 7. Cơ chế transaction và rollback
- Thao tác tạo đơn hàng gói gọn `insert_order` và toàn bộ `insert_order_item` trong một `with transaction(conn):` duy nhất.
- Nếu bất kỳ dòng sản phẩm nào lỗi, toàn bộ transaction tự động `rollback()`, bảo đảm không có đơn hàng thiếu chi tiết hoặc sai tổng tiền.

---

## 8. Cơ chế quản lý trạng thái
- Tuân thủ chính xác sơ đồ chuyển trạng thái trong `docs/status_transitions.md`:
  - `PENDING` → `PROCESSING`, `CANCELLED`
  - `PROCESSING` → `CONFIRMED`, `REJECTED`, `FAILED`
  - `CONFIRMED` → `COMPLETED`, `CANCELLED`
  - `COMPLETED`, `CANCELLED`, `REJECTED`, `FAILED`: trạng thái kết thúc, không cho chuyển tiếp.
- Sử dụng câu lệnh cập nhật có điều kiện `WHERE order_id = ? AND status = ?` để ngăn chặn race condition. Trả về `409 INVALID_ORDER_STATUS` nếu chuyển sai quy tắc.

---

## 9. Cơ chế chống tạo đơn hàng trùng
- Sử dụng `order_id` cấp trước (hoặc từ header `Idempotency-Key`) làm `PRIMARY KEY` trong `orders`.
- Khi xảy ra `sqlite3.IntegrityError` (kể cả khi nhiều request chạy đồng thời), hệ thống truy vấn lại đơn hàng hiện có và đối chiếu toàn bộ nội dung (`customer_id`, `note`, danh sách `items`):
  - **Giống hệt:** Trả về đơn hàng cũ kèm HTTP `200 OK`, không tạo thêm `orders` hay `order_items`.
  - **Khác nội dung:** Trả về `409 IDEMPOTENCY_CONFLICT`.

---

## 10. Kết quả kiểm thử kỹ thuật
Chạy toàn bộ bộ kiểm thử `.venv/bin/pytest tests/ -v`:
- `tests/unit/test_database.py`: **16/16 PASSED** (NV02).
- `tests/unit/test_schemas.py`: **23/23 PASSED** (NV03).
- `tests/unit/test_sales_service.py`: **13/13 PASSED** (Khách hàng, đơn hàng, transaction rollback, trạng thái, idempotency & concurrency).
- `tests/integration/test_sales_api.py`: **3/3 PASSED** (TestClient End-to-End API, ErrorResponse, ValidationError, OpenAPI).
- **Tổng cộng:** **55/55 PASSED** trong `0.54s`.

---

## 11. Kết quả kiểm tra API thực tế
- Khởi động độc lập `uvicorn backend.sales_service.main:app --port 8001`:
  - `GET /` → `200 OK`
  - `GET /health` → `200 OK` (`{"service":"sales_service","status":"running","version":"0.1.0"}`)
  - `GET /ready` → `200 OK` (`{"service":"sales_service","status":"ready","database":"connected","version":"0.1.0"}`)
  - `GET /docs` → `200 OK` (Swagger UI hiển thị đầy đủ 9 Internal endpoints)
  - `GET /internal/customers?page=1&page_size=2` → `200 OK` (trả về dữ liệu 5 khách hàng mẫu trong `sales.db`, `total_items: 5, total_pages: 3`)
  - `GET /internal/customers/KH001` → `200 OK`
  - `GET /internal/orders/summary` → `200 OK`
- Chạy `python start.py`: cả 5 dịch vụ Backend (`8000`–`8004`) và Frontend (`3000`) đều khởi động thành công, trả về `/ready` HTTP 200 và dừng sạch sẽ khi nhận tín hiệu `Ctrl+C`.

---

## 12. Kết quả đối chiếu API Contract
- Các đường dẫn, phương thức HTTP, Envelope (`ApiResponse`, `PaginatedData`, `ErrorResponse`), mã lỗi `ErrorCode` và trạng thái đơn hàng khớp 100% với đặc tả tại `docs/api_contract.md` và `docs/internal_api_contract.md`.
- Đã bổ sung `InternalOrderCreate` và `InternalOrderItemCreate` trong `sales_service/schemas.py` để tiếp nhận đầy đủ `order_id`, `product_name` và `unit_price` snapshot từ Integration Service mà vẫn giữ nguyên tương thích với các schema kiểm thử ở NV03.

---

## 13. Danh sách file đã tạo hoặc chỉnh sửa
- **Common:** `backend/common/exceptions.py` (bổ sung exception nghiệp vụ & `register_exception_handlers`), `backend/common/responses.py` (bổ sung `paginated_response`, chuẩn hóa Envelope).
- **Sales Service:** `backend/sales_service/schemas.py`, `repositories.py` (mới), `services.py`, `routes.py`, `main.py`, `README.md`.
- **Kiểm thử:** `tests/unit/test_sales_service.py` (mới), `tests/integration/test_sales_api.py` (mới).
- **Tài liệu & Postman:** `docs/internal_api_contract.md`, `docs/openapi/sales_internal.yaml`, `postman/MiniERP_API.postman_collection.json`, `docs/bao_cao_nhiem_vu_04.md` (mới).

---

## 14. Các hạn chế hoặc blocker còn tồn tại
- Sales Service chưa có quy trình đặt hàng hoàn chỉnh (chưa tự gọi sang Inventory, Invoice hay Payment) — điều này đúng với kiến trúc Hub & Spoke, sẽ được điều phối tại Integration Service ở nhiệm vụ sau.
- Các Public API trên Integration Service (`:8000`) vẫn đang ở trạng thái `PLANNED`.

---

## 15. Trạng thái Git
- Nhánh hiện tại: `feature/backend`.
- Không chỉnh sửa `frontend/`.
- Không commit các file database `.db`, `.env`, `.venv`.
- Chưa thực hiện commit hay push lên GitHub (chờ xác nhận).

---

## 16. Nội dung commit đề xuất bằng tiếng Việt
```bash
git add .
git commit -m "Hoàn thiện phân hệ quản lý bán hàng Sales Service" \
  -m "Nội dung hoàn thành:
- Nâng cấp common/exceptions.py và responses.py với Exception Handlers chuẩn hóa ErrorResponse.
- Xây dựng Repository Layer (repositories.py) với SQL tham số hóa cho customers, orders, order_items.
- Triển khai Services Layer (services.py) bảo đảm transaction nguyên tử, tính tiền VNĐ và chuyển trạng thái hợp lệ.
- Áp dụng cơ chế chống tạo đơn hàng trùng (Idempotency) bằng khóa chính order_id và đối chiếu nội dung.
- Hoàn thiện 9 Internal REST API trong routes.py và tích hợp vào main.py (port 8001).
- Viết 16 unit/integration test mới cho Sales Service; tổng cộng 55/55 test Pytest đạt 100%.
- Cập nhật OpenAPI, Postman Collection và tài liệu Sales Service."
```

---

## 17. Đề xuất nhiệm vụ tiếp theo
**Nhiệm vụ 05 – Xây dựng và Hoàn thiện Inventory Service (Port 8002, `stock.db`):**
1. Triển khai Repository, Service và Internal API quản lý sản phẩm (`products`).
2. Triển khai kiểm tra tồn kho (`POST /internal/stock/check`), nhập kho (`POST /internal/stock/import`), xuất kho nguyên tử (`POST /internal/stock/export`) và hoàn kho (`POST /internal/stock/restore`) có chống lặp qua `operation_id`.
3. Viết bộ kiểm thử unit & integration cho Inventory Service.
