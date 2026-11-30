# BÁO CÁO HOÀN THÀNH NHIỆM VỤ 06 – XÂY DỰNG VÀ HOÀN THIỆN INVOICE SERVICE CHO HỆ THỐNG MINIERP

> **Dự án:** MiniERP – Hệ thống ERP thu nhỏ (Bài tập lớn môn Nhập môn Tích hợp Hệ thống, PTIT)  
> **Chủ đề:** 08 – Tích hợp các phân hệ nghiệp vụ trong hệ thống ERP thu nhỏ  
> **Người thực hiện:** Thành viên 1 – Nhóm trưởng, Backend & System Integration Developer  
> **Nhánh Git:** `feature/backend`  
> **Thời gian:** 30/11/2026  
> **Trạng thái:** ✅ ĐÃ HOÀN THÀNH – SẴN SÀNG ĐỂ KIỂM TRA

---

## 1. Tổng quan kết quả
Trong Nhiệm vụ 06, phân hệ **Invoice Service** (Port `8003`, cơ sở dữ liệu `invoice.db`) đã được triển khai hoàn chỉnh:
- Xây dựng đầy đủ tầng Repository (`repositories.py`), tầng Nghiệp vụ (`services.py`), tầng HTTP Routes (`routes.py`) và Exception Handlers chuẩn hóa.
- Hoàn thiện **7 Internal REST API** quản lý tạo hóa đơn, tra cứu theo `invoice_id`/`order_id`, danh sách phân trang, cập nhật trạng thái thanh toán (`UNPAID -> PAID`), hủy hóa đơn và thống kê hóa đơn.
- Bảo đảm quy tắc mỗi `order_id` chỉ có tối đa 1 hóa đơn bằng `UNIQUE` constraint và `BEGIN IMMEDIATE`, bảo đảm trạng thái `PAID` luôn có `paid_at` và hóa đơn `CANCELLED` không thể chuyển sang `PAID`.
- Vượt qua **76/76 bài kiểm thử Pytest** (67 test cũ + 9 test mới cho Invoice Service).

---

## 2. Kiến trúc Invoice Service thực tế
```text
backend/invoice_service/
├── __init__.py       # Đánh dấu package
├── main.py           # Khởi tạo FastAPI, lifespan init_db(), exception handlers, /, /health, /ready
├── config.py         # Đọc biến môi trường (port 8003, đường dẫn invoice.db)
├── database.py       # Quản lý kết nối sqlite3 tới invoice.db và init_db()
├── models.py         # DDL Schema (invoices, indexes, CHECK constraints)
├── schemas.py        # Pydantic Schemas (InvoiceCreate, InvoicePaymentStatusUpdate, Summary)
├── repositories.py   # Truy vấn SQL tham số hóa (InvoiceRepository)
├── services.py       # Nghiệp vụ hóa đơn, BEGIN IMMEDIATE, kiểm soát trạng thái & idempotency
├── routes.py         # 7 Internal API endpoints (/internal/invoices...)
└── README.md         # Tài liệu riêng của Invoice Service
```

---

## 3. Danh sách Internal API đã triển khai

| STT | Method | Đường dẫn | Chức năng | HTTP Status |
|:---:|:---:|---|---|:---:|
| 1 | GET | `/internal/invoices/summary` | Thống kê số lượng và giá trị hóa đơn | 200 |
| 2 | GET | `/internal/invoices` | Danh sách hóa đơn phân trang & lọc | 200 |
| 3 | POST | `/internal/invoices` | Tạo hóa đơn mới (Idempotent theo `order_id`) | 201, 200, 409, 422 |
| 4 | GET | `/internal/invoices/order/{order_id}` | Tra cứu hóa đơn theo mã đơn hàng | 200, 404 |
| 5 | GET | `/internal/invoices/{invoice_id}` | Tra cứu hóa đơn theo mã hóa đơn | 200, 404 |
| 6 | PATCH | `/internal/invoices/{invoice_id}/payment-status` | Cập nhật `UNPAID -> PAID` | 200, 400, 404, 409 |
| 7 | POST | `/internal/invoices/{invoice_id}/cancel` | Hủy hóa đơn (`UNPAID` -> `CANCELLED`) | 200, 404, 409 |

---

## 4. Nghiệp vụ tạo hóa đơn
- Tự sinh `invoice_id` dạng `INV-<UUID8>` an toàn khi đồng thời.
- Mặc định `invoice_status = 'ACTIVE'`, `payment_status = 'UNPAID'`, `paid_at = NULL`, thời gian chuẩn ISO 8601 UTC.
- Kiểm tra `order_id`, `customer_id` không rỗng và `0 <= total_amount <= SQLITE_MAX_INT`.

---

## 5. Nghiệp vụ tra cứu hóa đơn
- Hỗ trợ tra cứu trực tiếp theo `invoice_id`, `order_id` (`404 INVOICE_NOT_FOUND` nếu không tồn tại).
- Hỗ trợ danh sách phân trang SQL (`LIMIT/OFFSET`), lọc theo `invoice_id`, `order_id`, `customer_id`, `payment_status`, `invoice_status`, `from_date`, `to_date`.
- Cung cấp thống kê `GET /internal/invoices/summary` tách bạch `paid_amount` với doanh thu thực thu từ Payment Service.

---

## 6. Cơ chế quản lý trạng thái
- Tuân thủ bảng tổ hợp hợp lệ: `ACTIVE/UNPAID`, `ACTIVE/PAID`, `CANCELLED/UNPAID`.
- Cấm tuyệt đối `CANCELLED/PAID`, cấm chuyển `PAID` ngược về `UNPAID`, cấm hủy hóa đơn đã `PAID`.

---

## 7. Cơ chế cập nhật trạng thái thanh toán
- Kiểm tra hóa đơn tồn tại và đang `ACTIVE` (trả `409 INVOICE_CANCELLED` nếu đã hủy).
- Nếu có truyền `amount`, đối chiếu khớp với `total_amount` (trả `400 PAYMENT_AMOUNT_MISMATCH` nếu lệch).
- Cập nhật có điều kiện `WHERE invoice_id = ? AND payment_status = 'UNPAID' AND invoice_status = 'ACTIVE'` và ghi `paid_at`.

---

## 8. Cơ chế chống tạo hóa đơn trùng
- Bảo đảm bằng `UNIQUE(order_id)` ở tầng SQLite và `BEGIN IMMEDIATE`.
- Khi `sqlite3.IntegrityError` xảy ra:
  - Nếu `customer_id` và `total_amount` khớp với hóa đơn đã có → Trả HTTP `200 OK` (Idempotent replay, giữ nguyên `payment_status` và `paid_at`).
  - Nếu khác nội dung → Trả `409 IDEMPOTENCY_CONFLICT`.

---

## 9. Cơ chế chống cập nhật thanh toán trùng
- Nếu hóa đơn đã `PAID` trước đó mà nhận lại yêu cầu `PAID`, hệ thống giữ nguyên `paid_at` ban đầu và không ghi đè dữ liệu.
- *(Ghi nhận hạn chế ở Mục 16 về việc phân biệt 2 mã giao dịch thanh toán khác nhau).*

---

## 10. Transaction và rollback
- Toàn bộ thao tác tạo hóa đơn, cập nhật thanh toán và hủy hóa đơn đều chạy trong `immediate_transaction(conn)`.
- Tự động `rollback()` khi có lỗi, không giữ transaction mở trong khi gọi dịch vụ khác.

---

## 11. Kết quả kiểm thử đồng thời
Đã kiểm chứng thành công bằng `ThreadPoolExecutor` trên kết nối độc lập:
1. Hai request lập hóa đơn đồng thời cùng `order_id` & nội dung → chỉ tạo 1 hóa đơn.
2. Hai request cùng `order_id` nhưng khác tổng tiền → 1 thành công, 1 bị từ chối `IDEMPOTENCY_CONFLICT`.
3. Hai request xác nhận thanh toán đồng thời → chỉ chuyển `UNPAID -> PAID` 1 lần, `paid_at` không bị ghi đè.

---

## 12. Kết quả kiểm thử kỹ thuật
Chạy `.venv/bin/pytest tests/ -v`:
- **NV02 (`test_database.py`):** 16/16 PASSED.
- **NV03 (`test_schemas.py`):** 23/23 PASSED.
- **NV04 (`test_sales_*`):** 16/16 PASSED.
- **NV05 (`test_inventory_*`):** 12/12 PASSED.
- **NV06 (`test_invoice_service.py` & `test_invoice_api.py`):** 9/9 PASSED.
- **Tổng cộng:** **76/76 PASSED** trong `0.77s`.

---

## 13. Kết quả kiểm tra API thực tế
Khởi động Invoice Service độc lập trên port `8003` (dữ liệu thử nghiệm `/tmp/minierp_nv06_live`):
- `GET /`, `/health`, `/ready`, `/docs` → `200 OK`.
- Tạo hóa đơn `ORD001` (`750000` VNĐ) → `201 Created` (`UNPAID`/`ACTIVE`).
- Gửi lại cùng request → `200 OK` (Idempotent replay, cùng `invoice_id`).
- Gửi cùng `ORD001` với `900000` VNĐ → `409 IDEMPOTENCY_CONFLICT`.
- Cập nhật `PAID` → `200 OK`, ghi nhận `paid_at`; gửi lại lần 2 → `paid_at` giữ nguyên không đổi.

---

## 14. Kết quả đối chiếu API Contract
- Khớp 100% với `docs/internal_api_contract.md` và `docs/openapi/invoice_internal.yaml`.

---

## 15. Danh sách file đã tạo hoặc chỉnh sửa
- **Common:** `backend/common/exceptions.py` (bổ sung `InvoiceNotFoundException`, `InvoiceAlreadyPaidException`, `InvoiceCancelledException`, `PaymentAmountMismatchException`).
- **Invoice Service:** `backend/invoice_service/schemas.py`, `repositories.py` (mới), `services.py`, `routes.py`, `main.py`, `README.md`.
- **Kiểm thử:** `tests/unit/test_invoice_service.py` (mới), `tests/integration/test_invoice_api.py` (mới).
- **Tài liệu & Postman:** `docs/internal_api_contract.md`, `docs/openapi/invoice_internal.yaml`, `postman/MiniERP_API.postman_collection.json`, `docs/bao_cao_nhiem_vu_06.md` (mới).

---

## 16. Các hạn chế, lỗi và blocker còn tồn tại
- Bảng `invoices` hiện tại chỉ lưu `payment_status` và `paid_at`, chưa có cột `payment_id` hay `transaction_code`. Do đó ở mức database của riêng Invoice Service, nếu một hóa đơn đã `PAID` nhận 2 yêu cầu cập nhật từ 2 giao dịch khác nhau, Invoice Service chưa thể tự phân biệt đó là retry của cùng giao dịch hay giao dịch mới (việc chặn 2 giao dịch `SUCCESS` cho cùng hóa đơn sẽ được bảo đảm chặt chẽ tại **Payment Service** bằng Unique Partial Index trong NV07 và điều phối tại **Integration Service** trong NV08).

---

## 17. Các thay đổi database được đề xuất (nếu có)
- Không bắt buộc thay đổi schema cho phạm vi bài tập lớn hiện tại.
- *(Tùy chọn mở rộng)*: Có thể bổ sung cột `payment_reference TEXT` vào bảng `invoices` nếu muốn lưu vết mã thanh toán trực tiếp trên hóa đơn.

---

## 18. Trạng thái Git
- Nhánh hiện tại: `feature/backend`.
- Không chỉnh sửa `frontend/`.
- Chưa commit hay push lên GitHub.

---

## 19. Nội dung commit đề xuất bằng tiếng Việt
```bash
git add .
git commit -m "Hoàn thiện phân hệ quản lý hóa đơn Invoice Service" \
  -m "Nội dung hoàn thành:
- Bổ sung các Exception hóa đơn trong common/exceptions.py.
- Xây dựng Repository Layer (repositories.py) với truy vấn tham số hóa và cập nhật có điều kiện.
- Triển khai Services Layer (services.py): tạo hóa đơn idempotent theo order_id, tra cứu, chuyển trạng thái UNPAID -> PAID, hủy hóa đơn.
- Hoàn thiện 7 Internal REST API trong routes.py và tích hợp vào main.py (port 8003).
- Viết 9 unit/integration test bao quát các kịch bản đồng thời; tổng cộng 76/76 test Pytest đạt 100%.
- Cập nhật OpenAPI, Postman Collection và tài liệu Invoice Service."
```

---

## 20. Đề xuất nhiệm vụ tiếp theo
**Nhiệm vụ 07 – Xây dựng và Hoàn thiện Payment Service (Port 8004, `payment.db`):**
1. Triển khai Repository, Service và Internal API tiếp nhận xác nhận thanh toán giả lập (`POST /internal/payments/confirm`), tra cứu giao dịch và kiểm tra giao dịch thành công theo hóa đơn.
2. Bảo đảm ràng buộc `transaction_code` duy nhất và Unique Partial Index (mỗi hóa đơn tối đa 1 giao dịch `SUCCESS`).
3. Viết bộ kiểm thử kỹ thuật cho Payment Service.
