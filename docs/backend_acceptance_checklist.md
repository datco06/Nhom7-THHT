# Bảng Nghiệm Thu Backend MiniERP (`docs/backend_acceptance_checklist.md`)

| Mã | Nhóm | Nội dung | Kết quả | Bằng chứng |
|---|---|---|---|---|
| ACC-01 | Kiến trúc | Hub & Spoke, 5 dịch vụ độc lập, 5 SQLite DB riêng, không dùng `ATTACH` | PASS | Kiểm tra mã nguồn `backend/` |
| ACC-02 | Cơ sở dữ liệu | `PRAGMA integrity_check` = `ok`, `foreign_key_check` = `0` trên cả 5 DB | PASS | Kết quả kiểm tra Python PRAGMA |
| ACC-03 | Sales Service | Quản lý khách hàng, đơn hàng, tính tổng tiền, transaction | PASS | `tests/unit/test_database.py`, `tests/end_to_end/test_erp_workflow.py` |
| ACC-04 | Inventory Service | Quản lý sản phẩm, xuất/nhập/hoàn kho, chống âm kho, `operation_id` | PASS | `tests/unit/test_inventory_service.py`, `tests/integration/test_inventory_api.py` |
| ACC-05 | Invoice Service | Tạo hóa đơn, chống trùng theo `order_id`, đồng bộ `PAID` | PASS | `tests/unit/test_invoice_service.py`, `tests/integration/test_invoice_api.py` |
| ACC-06 | Payment Service | Xác nhận thanh toán, khớp số tiền, chống trùng `transaction_code` | PASS | `tests/unit/test_payment_service.py`, `tests/integration/test_payment_api.py` |
| ACC-07 | Integration Service | Gateway `/api/*`, Saga Order & Payment, Idempotency, Compensation, Recovery | PASS | `tests/unit/test_integration_workflows.py`, `tests/end_to_end/test_erp_workflow.py` |
| ACC-08 | Nhật ký & Giám sát | Lọc dữ liệu nhạy cảm đệ quy, thống kê, đối soát dữ liệu | PASS | `tests/unit/test_integration_logger.py`, `tests/unit/test_reconciliation.py`, `tests/integration/test_monitoring_and_stats.py` |
| ACC-09 | Kiểm thử tổng thể | Toàn bộ bộ test Pytest | PASS | `.venv/bin/pytest tests/ -q` -> **101 passed** |
| ACC-10 | Bàn giao Frontend | Tài liệu bàn giao & hướng dẫn API sẵn sàng, không sửa `frontend/` | PASS | `docs/backend_handover.md`, `git status` |
