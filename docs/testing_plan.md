# Kế hoạch Kiểm thử – MiniERP

> **Thực hiện bởi:** Thành viên 3 (Tester)
> **Trạng thái:** Khởi tạo – Sẽ bổ sung chi tiết khi các phân hệ hoàn thành.

## 1. Phạm vi kiểm thử

### Giai đoạn 1 – Khởi tạo (hiện tại)
- ✅ Kiểm tra endpoint `/health` của 5 dịch vụ.
- ✅ Kiểm tra Swagger UI truy cập được.
- ✅ Kiểm tra Frontend load được.

### Giai đoạn 2 – Kiểm thử đơn vị (sau khi Backend hoàn thành)
- Kiểm thử từng API endpoint riêng lẻ bằng Postman.
- Kiểm thử validation dữ liệu đầu vào.
- Kiểm thử xử lý lỗi (404, 422, 400).

### Giai đoạn 3 – Kiểm thử tích hợp (sau khi tích hợp Backend + Frontend)
- Kiểm thử toàn bộ workflow: Tạo đơn hàng → Xuất kho → Tạo hóa đơn.
- Kiểm thử workflow thanh toán.
- Kiểm thử trường hợp không đủ hàng.

### Giai đoạn 4 – Kiểm thử End-to-End
- Kiểm thử từ giao diện Frontend đến database.
- Kiểm thử với nhiều đơn hàng đồng thời.

## 2. Danh sách test cases dự kiến

### TC-01: Kiểm tra dịch vụ đang chạy

| ID | Mô tả | Input | Expected |
|---|---|---|---|
| TC-01-01 | Health Integration Service | GET /health | 200, status=running |
| TC-01-02 | Health Sales Service | GET /health | 200, status=running |
| TC-01-03 | Health Inventory Service | GET /health | 200, status=running |
| TC-01-04 | Health Invoice Service | GET /health | 200, status=running |
| TC-01-05 | Health Payment Service | GET /health | 200, status=running |

### TC-02: Sales Service (dự kiến)

| ID | Mô tả | Input | Expected |
|---|---|---|---|
| TC-02-01 | Tạo khách hàng hợp lệ | POST /customers | 201 |
| TC-02-02 | Tạo khách hàng thiếu tên | POST /customers (no name) | 422 |
| TC-02-03 | Tạo đơn hàng hợp lệ | POST /orders | 201 |
| TC-02-04 | Tạo đơn hàng không có sản phẩm | POST /orders (empty) | 422 |

### TC-03: Inventory Service (dự kiến)

| ID | Mô tả | Input | Expected |
|---|---|---|---|
| TC-03-01 | Thêm sản phẩm hợp lệ | POST /products | 201 |
| TC-03-02 | Kiểm tra tồn kho đủ | POST /stock/check | 200, sufficient=true |
| TC-03-03 | Kiểm tra tồn kho không đủ | POST /stock/check | 200, sufficient=false |

### TC-04: Workflow tích hợp (dự kiến)

| ID | Mô tả | Expected |
|---|---|---|
| TC-04-01 | Workflow đặt hàng thành công | order_id + invoice_id trả về |
| TC-04-02 | Workflow đặt hàng – không đủ hàng | Lỗi, order cancelled |
| TC-04-03 | Workflow thanh toán thành công | Invoice status = paid |

## 3. Công cụ kiểm thử

- **Postman:** Kiểm thử API thủ công và tự động.
- **Pytest:** Unit test cho logic nghiệp vụ.
- **pytest-asyncio:** Kiểm thử async functions.

## 4. Bằng chứng kiểm thử cần thu thập

- Screenshot kết quả Postman cho từng test case.
- Postman Collection export (`.json`) lưu vào `postman/`.
- Screenshot giao diện Frontend khi tích hợp.
- Báo cáo kiểm thử tổng hợp.

## 5. Thư mục kiểm thử

```
tests/
├── unit/           # Kiểm thử đơn vị (Pytest)
├── integration/    # Kiểm thử tích hợp (Pytest + httpx)
└── end_to_end/     # Kiểm thử E2E
```
