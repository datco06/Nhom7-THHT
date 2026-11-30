# Quy trình Nghiệp vụ MiniERP

> **Lưu ý:** Tài liệu này mô tả quy trình nghiệp vụ **dự kiến**. Chưa triển khai bằng code trong giai đoạn này.

## 1. Workflow chính: Tạo đơn hàng và thanh toán

### Sơ đồ quy trình

```mermaid
flowchart TD
    A([Khách hàng gửi yêu cầu đặt hàng]) --> B[Frontend gửi POST /workflow/place-order\ntới Integration Service]
    B --> C[Integration Service: Tạo đơn hàng\ngọi Sales Service POST /orders]
    C --> D{Đơn hàng hợp lệ?}
    D -- Không --> E([Từ chối: Trả lỗi về Frontend])
    D -- Có --> F[Integration Service: Kiểm tra tồn kho\ngọi Inventory Service POST /stock/check]
    F --> G{Đủ hàng?}
    G -- Không --> H[Cập nhật đơn hàng: status=cancelled\ngọi Sales Service PATCH /orders/id/status]
    H --> I([Từ chối: Thông báo hết hàng về Frontend])
    G -- Có --> J[Xuất kho\ngọi Inventory Service POST /stock/export]
    J --> K[Tạo hóa đơn chưa thanh toán\ngọi Invoice Service POST /invoices]
    K --> L([Trả kết quả: order_id + invoice_id về Frontend])
    L --> M([Khách hàng xác nhận thanh toán])
    M --> N[Frontend gửi POST /workflow/confirm-payment\ntới Integration Service]
    N --> O[Integration Service: Ghi nhận thanh toán\ngọi Payment Service POST /payments]
    O --> P[Integration Service: Cập nhật hóa đơn sang paid\ngọi Invoice Service PATCH /invoices/id/status]
    P --> Q([Thanh toán hoàn tất])
```

## 2. Chi tiết từng bước

### Bước 1: Khách hàng tạo đơn hàng

**Actor:** Khách hàng (qua Frontend)
**Trigger:** Người dùng điền thông tin đơn hàng và nhấn "Đặt hàng"
**Input:** `customer_id`, danh sách sản phẩm (product_id, quantity)

### Bước 2: Kiểm tra tồn kho

**Actor:** Integration Service → Inventory Service
**Logic:**
- Với mỗi sản phẩm trong đơn: gọi `POST /api/v1/stock/check`.
- Nếu bất kỳ sản phẩm nào không đủ số lượng → từ chối toàn bộ đơn hàng.

### Bước 3a: Từ chối đơn hàng (không đủ hàng)

**Actor:** Integration Service → Sales Service
**Logic:** Cập nhật trạng thái đơn hàng thành `cancelled`.
**Output:** Thông báo lỗi kèm thông tin sản phẩm thiếu về Frontend.

### Bước 3b: Xuất kho (đủ hàng)

**Actor:** Integration Service → Inventory Service
**Logic:** Gọi `POST /api/v1/stock/export` cho từng sản phẩm.
**Kết quả:** Giảm `stock_qty`, tạo bản ghi `stock_movement` loại `export`.

### Bước 4: Tạo hóa đơn

**Actor:** Integration Service → Invoice Service
**Logic:** Gọi `POST /api/v1/invoices` với thông tin đơn hàng.
**Kết quả:** Hóa đơn được tạo với `status = unpaid`.

### Bước 5: Tiếp nhận thanh toán

**Actor:** Khách hàng → Frontend → Integration Service → Payment Service
**Logic:** Gọi `POST /api/v1/payments` với `invoice_id` và phương thức thanh toán.
**Kết quả:** Bản ghi thanh toán được lưu.

### Bước 6: Cập nhật hóa đơn thành đã thanh toán

**Actor:** Integration Service → Invoice Service
**Logic:** Gọi `PATCH /api/v1/invoices/{id}/status` với `{"status": "paid"}`.
**Kết quả:** Hóa đơn chuyển sang `status = paid`.

## 3. Trạng thái đơn hàng (Orders)

```
pending → confirmed → completed
         ↓
       cancelled
```

## 4. Trạng thái hóa đơn (Invoices)

```
unpaid → paid
       ↓
     cancelled
```

## 5. Trạng thái thanh toán (Payments)

```
pending → completed
        ↓
       failed
         ↓
      refunded
```

## 6. Ghi chú triển khai

- Toàn bộ workflow được thực hiện bởi `integration_service/workflow.py`.
- Mỗi bước phải được ghi nhật ký bằng `integration_logger.py`.
- Nếu bước nào thất bại, workflow dừng và ghi log lỗi.
- **Chưa có cơ chế rollback tự động trong giai đoạn v0.1.** Sẽ bổ sung ở phiên bản sau.
