# API Contract – MiniERP

> Tài liệu thống nhất API giữa Backend (Thành viên 1) và Frontend (Thành viên 2).
> **Trạng thái:** Khởi tạo – Chưa triển khai API nghiệp vụ.

## Quy ước chung

- **Base URL:** Frontend chỉ gọi Integration Service tại `http://127.0.0.1:8000`.
- **Định dạng:** JSON (`Content-Type: application/json`).
- **Phiên bản API:** `/api/v1/...`
- **Response envelope:**
```json
{
  "success": true,
  "message": "Thành công",
  "data": { ... }
}
```

---

## 1. Integration Service (:8000)

### Endpoints đã triển khai ✅

| Method | Path | Mô tả |
|---|---|---|
| GET | `/` | Trạng thái dịch vụ |
| GET | `/health` | Kiểm tra sức khỏe dịch vụ |

**Response mẫu `/health`:**
```json
{
  "service": "integration_service",
  "status": "running",
  "version": "0.1.0"
}
```

### Endpoints dự kiến ⏳

| Method | Path | Mô tả | Phân hệ điều phối |
|---|---|---|---|
| POST | `/api/v1/workflow/place-order` | Tạo đơn hàng tích hợp | Sales → Inventory → Invoice |
| POST | `/api/v1/workflow/confirm-payment` | Xác nhận thanh toán | Payment → Invoice |
| GET | `/api/v1/services/status` | Trạng thái toàn hệ thống | Tất cả |
| GET | `/api/v1/logs` | Danh sách nhật ký tích hợp | Integration DB |

---

## 2. Sales Service (:8001)

### Endpoints đã triển khai ✅

| Method | Path | Mô tả |
|---|---|---|
| GET | `/` | Trạng thái dịch vụ |
| GET | `/health` | Kiểm tra sức khỏe dịch vụ |

### Endpoints dự kiến ⏳

| Method | Path | Mô tả |
|---|---|---|
| POST | `/api/v1/customers` | Tạo khách hàng mới |
| GET | `/api/v1/customers` | Danh sách khách hàng |
| GET | `/api/v1/customers/{id}` | Chi tiết khách hàng |
| POST | `/api/v1/orders` | Tạo đơn hàng mới |
| GET | `/api/v1/orders` | Danh sách đơn hàng |
| GET | `/api/v1/orders/{id}` | Chi tiết đơn hàng |
| PATCH | `/api/v1/orders/{id}/status` | Cập nhật trạng thái đơn hàng |

---

## 3. Inventory Service (:8002)

### Endpoints đã triển khai ✅

| Method | Path | Mô tả |
|---|---|---|
| GET | `/` | Trạng thái dịch vụ |
| GET | `/health` | Kiểm tra sức khỏe dịch vụ |

### Endpoints dự kiến ⏳

| Method | Path | Mô tả |
|---|---|---|
| POST | `/api/v1/products` | Thêm sản phẩm mới |
| GET | `/api/v1/products` | Danh sách sản phẩm |
| GET | `/api/v1/products/{id}` | Chi tiết sản phẩm |
| PUT | `/api/v1/products/{id}` | Cập nhật sản phẩm |
| POST | `/api/v1/stock/check` | Kiểm tra tồn kho |
| POST | `/api/v1/stock/export` | Xuất kho |
| GET | `/api/v1/stock/movements` | Lịch sử nhập/xuất kho |

---

## 4. Invoice Service (:8003)

### Endpoints đã triển khai ✅

| Method | Path | Mô tả |
|---|---|---|
| GET | `/` | Trạng thái dịch vụ |
| GET | `/health` | Kiểm tra sức khỏe dịch vụ |

### Endpoints dự kiến ⏳

| Method | Path | Mô tả |
|---|---|---|
| POST | `/api/v1/invoices` | Tạo hóa đơn mới |
| GET | `/api/v1/invoices` | Danh sách hóa đơn |
| GET | `/api/v1/invoices/{id}` | Chi tiết hóa đơn |
| PATCH | `/api/v1/invoices/{id}/status` | Cập nhật trạng thái hóa đơn |

---

## 5. Payment Service (:8004)

### Endpoints đã triển khai ✅

| Method | Path | Mô tả |
|---|---|---|
| GET | `/` | Trạng thái dịch vụ |
| GET | `/health` | Kiểm tra sức khỏe dịch vụ |

### Endpoints dự kiến ⏳

| Method | Path | Mô tả |
|---|---|---|
| POST | `/api/v1/payments` | Tạo giao dịch thanh toán |
| GET | `/api/v1/payments` | Danh sách thanh toán |
| GET | `/api/v1/payments/{id}` | Chi tiết thanh toán |
| GET | `/api/v1/payments/invoice/{id}` | Thanh toán theo hóa đơn |
