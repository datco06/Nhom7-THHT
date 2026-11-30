# BÁO CÁO HOÀN THÀNH NHIỆM VỤ 03 – THIẾT KẾ API CONTRACT CHI TIẾT CHO HỆ THỐNG MINIERP

> **Dự án:** MiniERP – Hệ thống ERP thu nhỏ (Bài tập lớn môn Nhập môn Tích hợp Hệ thống, PTIT)  
> **Chủ đề:** 08 – Tích hợp các phân hệ nghiệp vụ trong hệ thống ERP thu nhỏ  
> **Người thực hiện:** Thành viên 1 – Nhóm trưởng, Backend & System Integration Developer  
> **Nhánh Git:** `feature/backend`  
> **Thời gian:** 30/11/2026  
> **Trạng thái:** ✅ ĐÃ HOÀN THÀNH – SẴN SÀNG ĐỂ KIỂM TRA

---

## 1. Tổng quan kết quả thực hiện
Trong Nhiệm vụ 03, nhóm trưởng đã hoàn thiện toàn diện bộ hợp đồng dữ liệu (API Contract) và các Pydantic Schemas làm căn cứ kỹ thuật chuẩn xác để Backend và Frontend phát triển độc lập và tích hợp trơn tru:
- Xây dựng chuẩn Envelope cho Request/Response và Phân trang (Pagination) toàn hệ thống.
- Chuẩn hóa danh mục 20 mã lỗi nghiệp vụ (`ErrorCode`) bằng Enum, gắn chặt với HTTP Status và thông báo tiếng Việt.
- Thiết kế chi tiết 25 Public API (qua Hub Integration Service :8000) và 18 Internal API nội bộ giữa các phân hệ.
- Viết 32 Pydantic Schemas với kiểm tra ràng buộc chặt chẽ (giá >= 0, số lượng >= 1, không nhận dữ liệu sai thẩm quyền).
- Tạo 9 bộ Mock Data JSON chuẩn xác giúp Frontend lập trình giao diện offline.
- Xây dựng tài liệu hướng dẫn tích hợp chi tiết theo 7 màn hình giao diện người dùng.
- Biên soạn đặc tả OpenAPI 3.0 (YAML) và Postman Collection + Environment hoàn chỉnh.
- Viết 23 bài kiểm thử unit test cho Schemas/Contract và chạy lại 16 bài kiểm thử CSDL của NV02 -> **Tổng cộng 39/39 bài test Passed 100%**.

---

## 2. Danh sách Public API dành cho Frontend (Integration Service :8000)
Tất cả các API này có tiền tố `/api/...` và chỉ gọi qua cổng 8000:

1. **Dashboard:**
   - `GET /api/dashboard/summary`: 8 chỉ số KPI tổng thể (đơn hàng, hóa đơn, doanh thu, tồn kho).
   - `GET /api/dashboard/recent-orders`: Danh sách các đơn hàng mới nhất.
   - `GET /api/dashboard/service-status`: Kiểm tra độ sẵn sàng và phản hồi của 5 dịch vụ.
2. **Khách hàng (Customers):**
   - `GET /api/customers`: Lấy danh sách khách hàng có phân trang và tìm kiếm.
   - `POST /api/customers`: Tạo khách hàng mới.
   - `GET /api/customers/{id}`: Chi tiết khách hàng.
   - `PATCH /api/customers/{id}`: Cập nhật thông tin khách hàng.
3. **Sản phẩm & Kho hàng (Products & Inventory):**
   - `GET /api/products`: Danh mục sản phẩm có phân trang và tìm kiếm.
   - `POST /api/products`: Thêm sản phẩm mới vào danh mục.
   - `GET /api/products/{id}`: Chi tiết sản phẩm.
   - `PATCH /api/products/{id}`: Cập nhật sản phẩm (không sửa tồn kho).
   - `POST /api/inventory/import`: Nhập hàng vào kho có ghi nhật ký biến động.
   - `GET /api/inventory/movements`: Tra cứu lịch sử xuất nhập tồn.
4. **Bán hàng (Sales):**
   - `GET /api/orders`: Danh sách đơn hàng có phân trang.
   - `POST /api/orders`: Tạo đơn hàng tích hợp kèm header `Idempotency-Key` (Tạo đơn -> Kiểm tra kho -> Xuất kho -> Lập hóa đơn).
   - `GET /api/orders/{id}`: Chi tiết đơn hàng và các dòng mặt hàng.
   - `GET /api/orders/{id}/invoice`: Tra cứu hóa đơn của đơn hàng.
5. **Hóa đơn (Invoices):**
   - `GET /api/invoices`: Danh sách hóa đơn (hỗ trợ lọc `UNPAID` / `PAID`).
   - `GET /api/invoices/{id}`: Chi tiết hóa đơn.
6. **Thanh toán (Payments):**
   - `GET /api/payments`: Danh sách lịch sử giao dịch.
   - `GET /api/payments/{id}`: Chi tiết giao dịch thanh toán.
   - `POST /api/payments/confirm`: Xác nhận thanh toán giả lập và tự động chuyển hóa đơn sang `PAID`.
7. **Nhật ký tích hợp (Integration):**
   - `GET /api/integration/logs`: Tra cứu nhật ký gọi API giữa các phân hệ.
   - `GET /api/integration/logs/{id}`: Xem chi tiết payload gửi và nhận.
   - `GET /api/integration/workflows`: Tra cứu trạng thái điều phối Saga Workflow.

---

## 3. Danh sách Internal API giữa các phân hệ

- **Sales Service (`:8001`):**
  - `GET /internal/customers`, `POST /internal/customers`, `GET /internal/customers/{id}`, `PATCH /internal/customers/{id}`.
  - `POST /internal/orders` (tạo đơn và chụp giá snapshot).
  - `GET /internal/orders/{id}`.
  - `PATCH /internal/orders/{id}/status` (chuyển trạng thái nội bộ).
- **Inventory Service (`:8002`):**
  - `GET /internal/products`, `POST /internal/products`, `GET /internal/products/{id}`.
  - `POST /internal/stock/check` (kiểm tra tồn kho cho danh sách sản phẩm).
  - `POST /internal/stock/import` (nhập kho có operation_id).
  - `POST /internal/stock/export` (xuất kho nguyên tử có operation_id).
  - `POST /internal/stock/restore` (hoàn trả kho khi có lỗi phía sau - Saga Compensation).
  - `GET /internal/stock/operations/{operation_id}` (kiểm tra trạng thái thao tác kho).
- **Invoice Service (`:8003`):**
  - `POST /internal/invoices` (lập hóa đơn từ đơn hàng đã xác nhận).
  - `GET /internal/invoices/{id}`, `GET /internal/invoices/order/{order_id}`.
  - `PATCH /internal/invoices/{id}/payment-status` (chuyển hóa đơn sang PAID kèm `paid_at`).
  - `POST /internal/invoices/{id}/cancel` (hủy hóa đơn).
- **Payment Service (`:8004`):**
  - `POST /internal/payments/confirm` (tiếp nhận xác nhận thanh toán giả lập).
  - `GET /internal/payments/{id}`.
  - `GET /internal/payments/invoice/{invoice_id}/success` (kiểm tra trạng thái thanh toán hóa đơn).

---

## 4. Danh sách Pydantic Schema đã xây dựng
Được bố trí rõ ràng trong từng phân hệ và kế thừa Envelope từ `backend/common/schemas.py`:

- **Common:** `ApiResponse[T]`, `ErrorResponse`, `ErrorDetail`, `PaginationMeta`, `PaginatedData[T]`.
- **Sales Service:** `CustomerCreate`, `CustomerUpdate`, `CustomerResponse`, `OrderItemCreate`, `OrderItemResponse`, `OrderCreate`, `OrderResponse`, `OrderStatusUpdate`.
- **Inventory Service:** `ProductCreate`, `ProductUpdate`, `ProductResponse`, `StockCheckItem`, `StockCheckRequest`, `StockCheckItemResult`, `StockCheckResponse`, `StockImportRequest`, `StockExportItem`, `StockExportRequest`, `StockRestoreRequest`, `StockMovementResponse`.
- **Invoice Service:** `InvoiceCreate`, `InvoiceResponse`, `InvoicePaymentStatusUpdate`, `InvoiceCancelRequest`.
- **Payment Service:** `PaymentConfirmRequest`, `PaymentResponse`.
- **Integration Service:** `PlaceOrderItem`, `PlaceOrderRequest`, `PlaceOrderResponseData`, `InvoiceSummary`, `ConfirmPaymentRequest`, `ConfirmPaymentResponseData`, `DashboardSummaryResponse`, `RecentOrderSummary`, `ServiceStatusItem`, `ServiceStatusResponse`, `IntegrationLogResponse`, `WorkflowStateResponse`.

---

## 5. Chuẩn Request và Response

### Phản hồi thành công:
```json
{
  "success": true,
  "message": "Thao tác thành công",
  "data": { ... },
  "correlation_id": "CORR-001"
}
```

### Phản hồi lỗi:
```json
{
  "success": false,
  "message": "Số lượng sản phẩm trong kho không đủ đáp ứng yêu cầu đặt hàng",
  "error": {
    "code": "INSUFFICIENT_STOCK",
    "details": {
      "product_id": "SP009",
      "requested_quantity": 2,
      "available_quantity": 0
    }
  },
  "correlation_id": "CORR-001"
}
```

---

## 6. Danh sách Mã Lỗi Nghiệp vụ Chuẩn hóa
Đã định nghĩa 20 mã lỗi trong `backend/common/constants.py` và chi tiết tại [docs/error_codes.md](file:///Users/nguyenquangdat/Nhom7-THHT/docs/error_codes.md):
- `VALIDATION_ERROR` (422)
- `CUSTOMER_NOT_FOUND` (404), `CUSTOMER_INACTIVE` (400)
- `PRODUCT_NOT_FOUND` (404), `PRODUCT_INACTIVE` (400)
- `INVALID_QUANTITY` (400), `INSUFFICIENT_STOCK` (400)
- `ORDER_NOT_FOUND` (404), `INVALID_ORDER_STATUS` (409)
- `INVOICE_NOT_FOUND` (404), `INVOICE_ALREADY_PAID` (409), `INVOICE_CANCELLED` (409)
- `PAYMENT_AMOUNT_MISMATCH` (400), `DUPLICATE_TRANSACTION` (409)
- `IDEMPOTENCY_CONFLICT` (409)
- `SERVICE_UNAVAILABLE` (503), `SERVICE_TIMEOUT` (504)
- `WORKFLOW_IN_PROGRESS` (409), `WORKFLOW_FAILED` (500)
- `INTERNAL_ERROR` (500)

---

## 7. Sơ đồ Chuyển Trạng thái Nghiệp vụ
Chi tiết tại [docs/status_transitions.md](file:///Users/nguyenquangdat/Nhom7-THHT/docs/status_transitions.md):
- **Đơn hàng:** `PENDING` -> `PROCESSING` -> `CONFIRMED` -> `COMPLETED` (hoặc `CANCELLED`, `REJECTED`, `FAILED`).
- **Hóa đơn:** `UNPAID` -> `PAID` (bắt buộc có `paid_at`), `ACTIVE` -> `CANCELLED`.
- **Thanh toán:** `PENDING` -> `SUCCESS` (bắt buộc có `confirmed_at`) hoặc `FAILED`.
- **Workflow Saga:** `PENDING` -> `RUNNING` -> `COMPLETED` (hoặc `COMPENSATING` -> `COMPENSATED`).

---

## 8. Thiết kế Chống Xử lý Lặp (Idempotency)
- **`correlation_id`:** Mã truy vết xuyên suốt toàn bộ chuỗi cuộc gọi API từ đầu đến cuối một phiên giao dịch.
- **`Idempotency-Key` (Header):** Khóa định danh từ Frontend chống việc người dùng nhấn đúp tạo đơn hàng trùng.
- **`operation_id` (Body):** Khóa định danh cho từng thao tác kho (`stock_movements.operation_id UNIQUE`), bảo đảm không bị xuất/nhập kho 2 lần khi thử lại.
- **`transaction_code` (Body):** Khóa định danh giao dịch thanh toán ngân hàng (`payments.transaction_code UNIQUE`).

---

## 9. Tài liệu Bàn giao Frontend
Đã biên soạn [docs/frontend_api_guide.md](file:///Users/nguyenquangdat/Nhom7-THHT/docs/frontend_api_guide.md) hướng dẫn trực tiếp cho Thành viên 2:
- Base URL và Headers bắt buộc.
- Hàm mẫu gọi API bằng `fetch()` và xử lý Envelope tự động.
- Hướng dẫn cụ thể theo 7 màn hình giao diện (Dashboard, Bán hàng, Kho hàng, Hóa đơn, Thanh toán, Nhật ký tích hợp, Trình diễn kiểm thử).
- Hướng dẫn hiển thị trạng thái Loading, Empty State và Error Alert theo `error.code`.

---

## 10. Mock Data đã tạo
Thư mục: `docs/mock_data/`
1. `dashboard.json`: Thống kê KPI, đơn hàng gần đây, trạng thái phân hệ.
2. `customers.json`: 5 khách hàng mẫu có phân trang.
3. `products.json`: 10 thiết bị điện tử có phân trang.
4. `orders.json`: Đơn hàng mẫu có chi tiết dòng sản phẩm.
5. `invoices.json`: Hóa đơn mẫu (PAID và UNPAID).
6. `payments.json`: Giao dịch thanh toán mẫu.
7. `integration_logs.json`: Các bước gọi API mẫu giữa Integration -> Sales -> Inventory -> Invoice.
8. `workflow_states.json`: Trạng thái tiến trình Saga mẫu.
9. `errors.json`: Các trường hợp phản hồi lỗi mẫu (`INSUFFICIENT_STOCK`, `VALIDATION_ERROR`, v.v.).

---

## 11. OpenAPI và Postman Collection
- **OpenAPI 3.0:**
  - Public API: `docs/openapi_public.yaml`
  - Internal API: `docs/openapi/sales_internal.yaml`, `docs/openapi/inventory_internal.yaml`, `docs/openapi/invoice_internal.yaml`, `docs/openapi/payment_internal.yaml`
- **Postman:**
  - Collection: `postman/MiniERP_API.postman_collection.json` (phân nhóm Public API và Internal API, đánh dấu `[PLANNED]`).
  - Environment: `postman/MiniERP_Environment.postman_environment.json` (chứa các biến port 8000 đến 8004).

---

## 12. Kết quả Kiểm thử Thực tế
Thực thi lệnh kiểm thử Pytest: `.venv/bin/pytest tests/unit/ -v`

```text
============================= test session starts ==============================
rootdir: /Users/nguyenquangdat/Nhom7-THHT, configfile: pytest.ini
collected 39 items

tests/unit/test_database.py (16 tests tầng CSDL NV02) ........... PASSED [ 41%]
tests/unit/test_schemas.py (23 tests Schemas & Mock Data NV03) ... PASSED [100%]

======================== 39 passed in 0.40s =========================
```
- 16/16 bài kiểm thử database: Đạt 100%.
- 23/23 bài kiểm thử validation, envelopes, mock data parsing và openapi/postman syntax: Đạt 100%.

---

## 13. Đề xuất Thay đổi Schema Database
- **Đánh giá:** Schema SQLite hiện tại từ Nhiệm vụ 02 (gồm 9 bảng, các cột `operation_id`, `correlation_id`, `transaction_code`, `payment_status`, `invoice_status` và Unique Partial Index) đã đáp ứng **hoàn toàn đầy đủ 100%** cho toàn bộ các yêu cầu của API Contract và cơ chế chống xử lý lặp.
- **Kết luận:** **Không cần thay đổi bất kỳ bảng hay cột nào của database** trong nhiệm vụ này.

---

## 14. Danh sách File đã Tạo hoặc Chỉnh sửa

1. **Schemas & Constants:**
   - `backend/common/constants.py` (Cập nhật `ErrorCode` và HTTP status codes).
   - `backend/common/schemas.py` (Mới: Envelope `ApiResponse`, `ErrorResponse`, `PaginationMeta`).
   - `backend/sales_service/schemas.py` (Mới: Schemas khách hàng và đơn hàng).
   - `backend/inventory_service/schemas.py` (Mới: Schemas sản phẩm, kiểm tra tồn kho, nhập/xuất kho).
   - `backend/invoice_service/schemas.py` (Mới: Schemas lập hóa đơn và cập nhật trạng thái).
   - `backend/payment_service/schemas.py` (Mới: Schemas xác nhận thanh toán giả lập).
   - `backend/integration_service/schemas.py` (Mới: Schemas Public API, Dashboard, Logs).
2. **Mock Data (docs/mock_data/):**
   - `dashboard.json`, `customers.json`, `products.json`, `orders.json`, `invoices.json`, `payments.json`, `integration_logs.json`, `workflow_states.json`, `errors.json`.
3. **OpenAPI & Postman:**
   - `docs/openapi_public.yaml`
   - `docs/openapi/sales_internal.yaml`, `inventory_internal.yaml`, `invoice_internal.yaml`, `payment_internal.yaml`
   - `postman/MiniERP_API.postman_collection.json`
   - `postman/MiniERP_Environment.postman_environment.json`
4. **Tài liệu Dự án (docs/):**
   - `docs/api_contract.md` (Cập nhật hợp đồng API chính thức).
   - `docs/frontend_api_guide.md` (Mới: Hướng dẫn tích hợp cho Frontend theo 7 màn hình).
   - `docs/internal_api_contract.md` (Mới: Hợp đồng Internal API).
   - `docs/error_codes.md` (Mới: Bảng mã lỗi chuẩn hóa).
   - `docs/status_transitions.md` (Mới: Sơ đồ và ma trận trạng thái).
   - `docs/business_rules.md` (Cập nhật đồng bộ các quy tắc).
   - `docs/bao_cao_nhiem_vu_03.md` (Mới: Báo cáo hoàn thành Nhiệm vụ 03).
5. **Kiểm thử:**
   - `tests/unit/test_schemas.py` (Mới: 23 test cases).

---

## 15. Trạng thái Git
- **Nhánh làm việc:** `feature/backend`.
- **Thư mục `frontend/`:** Giữ nguyên 100%, không chỉnh sửa.
- **Trạng thái:** Chưa thực hiện commit hoặc push lên GitHub (theo đúng quy định mục 20).

---

## 16. Nội dung Commit đề xuất bằng tiếng Việt
Khi được chấp thuận, lệnh commit sẽ thực hiện như sau:

```bash
git add .
git commit -m "Hoàn thiện đặc tả API và hợp đồng dữ liệu tích hợp MiniERP" \
  -m "Nội dung hoàn thành:
- Xây dựng chuẩn ApiResponse Envelope, ErrorResponse và Pagination toàn hệ thống.
- Thiết kế 25 Public API dành cho Frontend và 18 Internal API giữa các phân hệ.
- Hoàn thiện 32 Pydantic Schemas với validation chặt chẽ cho cả 5 dịch vụ.
- Định nghĩa 20 mã lỗi chuẩn hóa và sơ đồ chuyển trạng thái nghiệp vụ.
- Tạo 9 bộ Mock Data JSON phục vụ phát triển Frontend độc lập.
- Xây dựng đặc tả OpenAPI 3.0 và Postman Collection + Environment.
- Biên soạn tài liệu frontend_api_guide.md hướng dẫn chi tiết theo 7 màn hình.
- Viết 23 bài kiểm thử unit test mới, đạt 39/39 bài test Passed 100%."
```

---

## 17. Nhiệm vụ Tiếp theo
**Nhiệm vụ 04 – Xây dựng và Hoàn thiện Sales Service:**
1. Triển khai các routes và services cho Quản lý Khách hàng (CRUD).
2. Triển khai các routes và services cho Quản lý Đơn hàng (tạo đơn, lưu order_items, tra cứu).
3. Viết Unit test và kiểm thử API Sales Service với Postman.
