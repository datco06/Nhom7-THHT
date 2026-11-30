# BÁO CÁO HOÀN THÀNH NHIỆM VỤ 07 – XÂY DỰNG VÀ HOÀN THIỆN PAYMENT SERVICE CHO HỆ THỐNG MINIERP

> **Dự án:** MiniERP – Hệ thống ERP thu nhỏ (Bài tập lớn môn Nhập môn Tích hợp Hệ thống, PTIT)  
> **Chủ đề:** 08 – Tích hợp các phân hệ nghiệp vụ trong hệ thống ERP thu nhỏ  
> **Người thực hiện:** Thành viên 1 – Nhóm trưởng, Backend & System Integration Developer  
> **Nhánh Git:** `feature/backend`  
> **Thời gian:** 30/11/2026  
> **Trạng thái:** ✅ ĐÃ HOÀN THÀNH – SẴN SÀNG ĐỂ KIỂM TRA

---

## 1. Tổng quan kết quả thực hiện
Trong Nhiệm vụ 07, phân hệ **Payment Service** (Port `8004`, cơ sở dữ liệu `payment.db`) đã được triển khai hoàn chỉnh, khép kín toàn bộ 4 phân hệ nghiệp vụ cốt lõi của MiniERP:
- Xây dựng đầy đủ tầng Repository (`repositories.py`), tầng Nghiệp vụ (`services.py`), tầng HTTP Routes (`routes.py`) và Exception Handlers chuẩn hóa.
- Hoàn thiện **6 Internal REST API** tiếp nhận xác nhận thanh toán giả lập (`CASH`, `BANK_TRANSFER`), tra cứu theo `payment_id`, `transaction_code`, `invoice_id` (`SUCCESS`), danh sách phân trang và thống kê doanh thu thực thu mô phỏng.
- Bảo đảm tuyệt đối quy tắc chống thanh toán trùng bằng `BEGIN IMMEDIATE`, `UNIQUE(transaction_code)` và Unique Partial Index `uq_payments_invoice_success`.
- Hoàn thành rà soát mức độ sẵn sàng của cả 4 phân hệ ERP tại `docs/integration_readiness.md`.
- Vượt qua **85/85 bài kiểm thử Pytest** (76 test cũ + 9 test mới cho Payment Service).

---

## 2. Kiến trúc Payment Service thực tế
```text
backend/payment_service/
├── __init__.py       # Đánh dấu package
├── main.py           # Khởi tạo FastAPI, lifespan init_db(), exception handlers, /, /health, /ready
├── config.py         # Đọc biến môi trường (port 8004, đường dẫn payment.db)
├── database.py       # Quản lý kết nối sqlite3 tới payment.db và init_db()
├── models.py         # DDL Schema (payments, uq_payments_invoice_success, CHECK constraints)
├── schemas.py        # Pydantic Schemas (PaymentConfirmRequest, PaymentResponse, Summary)
├── repositories.py   # Truy vấn SQL tham số hóa (PaymentRepository)
├── services.py       # Nghiệp vụ thanh toán, BEGIN IMMEDIATE, đối chiếu tiền & idempotency
├── routes.py         # 6 Internal API endpoints (/internal/payments...)
└── README.md         # Tài liệu riêng của Payment Service
```

---

## 3. Danh sách Internal API đã triển khai

| STT | Method | Đường dẫn | Chức năng | HTTP Status |
|:---:|:---:|---|---|:---:|
| 1 | GET | `/internal/payments/summary` | Thống kê doanh thu thực thu (chỉ tính `SUCCESS`) | 200 |
| 2 | GET | `/internal/payments` | Danh sách giao dịch phân trang & lọc | 200 |
| 3 | POST | `/internal/payments/confirm` | Xác nhận thanh toán giả lập (Idempotent) | 201, 200, 400, 409, 422 |
| 4 | GET | `/internal/payments/transaction/{transaction_code}` | Tra cứu theo mã giao dịch | 200, 404 |
| 5 | GET | `/internal/payments/invoice/{invoice_id}/success` | Tra cứu giao dịch `SUCCESS` của hóa đơn | 200, 404 |
| 6 | GET | `/internal/payments/{payment_id}` | Tra cứu theo `payment_id` | 200, 404 |

---

## 4. Nghiệp vụ xác nhận thanh toán
- Chỉ hỗ trợ `CASH` và `BANK_TRANSFER` (giả lập phục vụ bài tập lớn, không lưu số thẻ/OTP/mật khẩu ngân hàng).
- Kiểm tra trạng thái hóa đơn nếu truyền sang (`409 INVOICE_CANCELLED` nếu `CANCELLED`).

---

## 5. Cơ chế kiểm tra số tiền
- Bắt buộc `amount` là số nguyên dương VNĐ (`> 0`, `<= SQLITE_MAX_INT`).
- Khi Integration Service truyền `expected_amount`, đối chiếu `amount == expected_amount`; nếu thiếu hoặc thừa tiền → từ chối với `400 PAYMENT_AMOUNT_MISMATCH`.

---

## 6. Quản lý mã giao dịch
- Tự sinh `payment_id` dạng `PAY-<UUID8>` an toàn khi đồng thời.
- `transaction_code` có ràng buộc `UNIQUE NOT NULL` trong `payment.db`, tách biệt hoàn toàn với `payment_id`, `invoice_id` và `correlation_id`.

---

## 7. Quản lý trạng thái thanh toán
- Tuân thủ Enum `PENDING`, `SUCCESS`, `FAILED`.
- Giao dịch xác nhận hợp lệ được ghi nhận `SUCCESS` kèm `confirmed_at` chuẩn ISO 8601 UTC. Không cho phép sửa đổi hoặc chuyển ngược `SUCCESS`.

---

## 8. Cơ chế chống thanh toán trùng
- **Cùng `transaction_code` + cùng nội dung:** Trả HTTP `200 OK` với bản ghi cũ (giữ nguyên `payment_id`, `confirmed_at`, không cộng doanh thu lần 2).
- **Cùng `transaction_code` + khác nội dung:** Trả `409 IDEMPOTENCY_CONFLICT`.
- **Khác `transaction_code` + cùng `invoice_id` đã có `SUCCESS`:** Trả `409 INVOICE_ALREADY_PAID` nhờ kiểm tra nghiệp vụ và Unique Partial Index `uq_payments_invoice_success`.

---

## 9. Cơ chế transaction và rollback
- Toàn bộ thao tác ghi trong `confirm_payment` chạy trong `immediate_transaction(conn)` (`BEGIN IMMEDIATE`), tự động `rollback()` nếu phát sinh lỗi.

---

## 10. Cơ chế kiểm soát đồng thời
Đã kiểm chứng thành công bằng `ThreadPoolExecutor` trên kết nối độc lập:
1. Hai request đồng thời cùng `transaction_code` → chỉ 1 bản ghi `SUCCESS`, doanh thu tăng 1 lần.
2. Hai mã giao dịch khác nhau (`TXN-A`, `TXN-B`) cùng thanh toán 1 hóa đơn → chỉ 1 `SUCCESS`, cái còn lại `INVOICE_ALREADY_PAID`.
3. Hai request cạnh tranh cùng `transaction_code` nhưng khác số tiền → 1 thành công, 1 `IDEMPOTENCY_CONFLICT`.

---

## 11. Tra cứu giao dịch
- Đầy đủ API tra cứu theo `payment_id`, `transaction_code`, `invoice_id` (`SUCCESS`) và danh sách phân trang lọc đa tiêu chí.

---

## 12. Thống kê doanh thu
- `GET /internal/payments/summary` tính `total_success_amount`, `cash_amount`, `bank_transfer_amount` chỉ từ các bản ghi có `status = 'SUCCESS'`, loại trừ hoàn toàn `FAILED` và `PENDING`.

---

## 13. Kết quả kiểm thử kỹ thuật
Chạy `.venv/bin/pytest tests/ -v`:
- **NV02–NV06:** 76/76 PASSED.
- **NV07 (`test_payment_service.py` & `test_payment_api.py`):** 9/9 PASSED.
- **Tổng cộng:** **85/85 PASSED** trong `0.86s`.

---

## 14. Kết quả kiểm tra API thực tế
Khởi động Payment Service độc lập trên port `8004` (`/tmp/minierp_nv07_live`):
- `GET /`, `/health`, `/ready`, `/docs` → `200 OK`.
- Bước 1: `TXN001` (`750000` VNĐ) → `201 Created`, `SUCCESS`.
- Bước 2: Gửi lại `TXN001` → `200 OK` (Idempotent replay, giữ nguyên `payment_id` & `confirmed_at`).
- Bước 3: `TXN001` đổi số tiền `800000` → `409 IDEMPOTENCY_CONFLICT`.
- Bước 4: `TXN002` cho cùng `INV001` → `409 INVOICE_ALREADY_PAID`.
- Bước 5: `GET /internal/payments/summary` → `total_success_amount: 750000` (chỉ tính 1 lần).

---

## 15. Kết quả đối chiếu API Contract
- Khớp 100% với `docs/internal_api_contract.md` và `docs/openapi/payment_internal.yaml`.
- Đã bổ sung `PAYMENT_NOT_FOUND` (404) vào `backend/common/constants.py` và `docs/error_codes.md`.

---

## 16. Mức độ sẵn sàng của bốn phân hệ ERP
Đã hoàn thành rà soát chi tiết tại [docs/integration_readiness.md](file:///Users/nguyenquangdat/Nhom7-THHT/docs/integration_readiness.md):
- Cả 4 phân hệ (**Sales :8001**, **Inventory :8002**, **Invoice :8003**, **Payment :8004**) đều đã ở trạng thái **🟢 Sẵn sàng** cho NV08.

---

## 17. Danh sách file đã tạo hoặc chỉnh sửa
- **Common:** `backend/common/constants.py`, `backend/common/exceptions.py`.
- **Payment Service:** `backend/payment_service/schemas.py`, `repositories.py` (mới), `services.py`, `routes.py`, `main.py`, `README.md`.
- **Kiểm thử:** `tests/unit/test_payment_service.py` (mới), `tests/integration/test_payment_api.py` (mới).
- **Tài liệu & Postman:** `docs/error_codes.md`, `docs/internal_api_contract.md`, `docs/openapi/payment_internal.yaml`, `docs/integration_readiness.md` (mới), `postman/MiniERP_API.postman_collection.json`, `docs/bao_cao_nhiem_vu_07.md` (mới).

---

## 18. Các lỗi, hạn chế và blocker còn tồn tại
- Hóa đơn có `total_amount = 0` (đơn hàng 0 VNĐ) không thể thanh toán qua `payments` do ràng buộc `amount > 0` (đã ghi nhận quy ước xử lý ở NV08 tại `docs/integration_readiness.md`).

---

## 19. Các thay đổi database được đề xuất (nếu có)
- Không cần thay đổi schema `payment.db`.

---

## 20. Trạng thái Git
- Nhánh hiện tại: `feature/backend`.
- Không chỉnh sửa `frontend/`.
- Chưa commit hay push lên GitHub.

---

## 21. Nội dung commit đề xuất bằng tiếng Việt
```bash
git add .
git commit -m "Hoàn thiện phân hệ quản lý thanh toán Payment Service" \
  -m "Nội dung hoàn thành:
- Bổ sung PAYMENT_NOT_FOUND và Exception thanh toán trong common.
- Xây dựng Repository Layer (repositories.py) với truy vấn tham số hóa và thống kê doanh thu SUCCESS.
- Triển khai Services Layer (services.py) bảo đảm chống thanh toán trùng qua BEGIN IMMEDIATE, UNIQUE(transaction_code) và Unique Partial Index.
- Hoàn thiện 6 Internal REST API trong routes.py và tích hợp vào main.py (port 8004).
- Viết 9 unit/integration test bao quát các kịch bản đồng thời; tổng cộng 85/85 test Pytest đạt 100%.
- Rà soát sẵn sàng tích hợp 4 phân hệ tại docs/integration_readiness.md và cập nhật tài liệu Payment Service."
```

---

## 22. Đề xuất nhiệm vụ tiếp theo
**Nhiệm vụ 08 – Xây dựng và Hoàn thiện Integration Service (Port 8000, `integration.db`):**
1. Triển khai HTTP Client (`api_client.py`) giao tiếp với 4 phân hệ qua `httpx.AsyncClient` có timeout và `X-Correlation-ID`.
2. Triển khai `integration_logger.py` ghi nhật ký tích hợp (`integration_logs`) và `workflow.py` lưu trạng thái Saga (`workflow_states`).
3. Triển khai toàn bộ **Public API** (`/api/dashboard/*`, `/api/customers/*`, `/api/products/*`, `/api/inventory/*`, `/api/orders/*`, `/api/invoices/*`, `/api/payments/*`, `/api/integration/*`) phục vụ Frontend.
4. Viết bộ kiểm thử tích hợp liên phân hệ End-to-End.
