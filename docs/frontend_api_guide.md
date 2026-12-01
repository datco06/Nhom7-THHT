# Hướng dẫn Tích hợp API dành cho Frontend – MiniERP

> **Tài liệu bàn giao chính thức cho:** Thành viên 2 (Frontend Developer).  
> **Mục tiêu:** Hướng dẫn chi tiết cách kết nối giao diện HTML/CSS/JavaScript với Backend thông qua Integration Service.

---

## 1. Thông tin Kết nối Chung

- **Base URL duy nhất:** `http://127.0.0.1:8000`
- **CORS:** Backend đã mở cấu hình cho phép nguồn `http://127.0.0.1:3000` và `http://localhost:3000`.
- **Headers bắt buộc khi gửi dữ liệu (POST/PATCH):**
  ```javascript
  {
    "Content-Type": "application/json",
    "Accept": "application/json"
  }
  ```
- **Quy tắc quan trọng:** Frontend **chỉ gửi yêu cầu tới cổng 8000**. Không gọi trực tiếp tới 8001, 8002, 8003, 8004.

---

## 2. Chuẩn Xử lý Phản hồi (Envelope Parsing)

Mọi phản hồi từ hệ thống đều tuân thủ cấu trúc đồng nhất:

```javascript
async function callApi(endpoint, options = {}) {
    const response = await fetch(`http://127.0.0.1:8000${endpoint}`, {
        ...options,
        headers: {
            Accept: 'application/json',
            ...(options.body ? { 'Content-Type': 'application/json' } : {}),
            ...options.headers
        }
    });
    const result = await response.json();

    if (!response.ok || !result.success) {
        const error = result.error || {};
        throw new Error(`${error.code || 'UNKNOWN_ERROR'}: ${result.message || 'Đã có lỗi xảy ra'}`);
    }

    return result.data;
}
```

Ở giao diện, lỗi HTTP, lỗi nghiệp vụ và lỗi kết nối cần được hiển thị rõ ràng; không thay dữ liệu lỗi bằng dữ liệu mẫu. Mọi yêu cầu ghi dữ liệu phải gửi JSON và các workflow tạo đơn/thanh toán nên có `Idempotency-Key`.

---

## 3. Hướng dẫn Triển khai theo 7 Màn hình Giao diện

### Màn hình 1: Dashboard (`frontend/pages/dashboard.html`)
- **Dữ liệu hiển thị:**
  - 8 thẻ chỉ số KPI: Tổng đơn hàng, Đơn hoàn tất, Hóa đơn chưa trả, Hóa đơn đã trả, Doanh thu thực thu, Tổng sản phẩm, Tổng tồn kho, Sản phẩm sắp hết hàng.
  - Bảng "Đơn hàng gần đây" (5 đơn mới nhất).
  - Khối "Trạng thái phân hệ" (Trạng thái và thời gian phản hồi của 5 dịch vụ).
- **API cần gọi khi tải trang:**
  1. `GET /api/dashboard/summary` -> Đổ vào các thẻ KPI.
  2. `GET /api/dashboard/recent-orders` -> Đổ vào bảng đơn gần đây.
  3. `GET /api/dashboard/services-status` -> Hiển thị trạng thái và thời gian phản hồi 5 dịch vụ.

---

### Màn hình 2: Quản lý Bán hàng (`frontend/pages/sales.html`)
- **Dữ liệu hiển thị:**
  - Danh sách đơn hàng có phân trang (`page`, `page_size`), lọc theo trạng thái.
  - Modal hoặc Biểu mẫu "Tạo đơn hàng mới":
    - Chọn khách hàng từ dropdown (gọi `GET /api/customers`).
    - Chọn sản phẩm và nhập số lượng (gọi `GET /api/products`).
    - Nút "Xác nhận đặt hàng".
- **API gọi khi người dùng đặt hàng:**
  - `POST /api/orders`
  - **Header khuyên dùng:** `"Idempotency-Key": "ORD-" + Date.now()` (tránh việc nhấn nút 2 lần tạo 2 đơn trùng nhau).
  - **Body gửi đi:**
    ```json
    {
      "customer_id": "KH001",
      "items": [
        { "product_id": "SP001", "quantity": 2 }
      ],
      "note": "Giao giờ hành chính"
    }
    ```
- **Xử lý phản hồi:**
  - Thành công: Hiển thị thông báo "Tạo đơn thành công", cập nhật lại bảng đơn hàng và hiển thị hóa đơn vừa sinh.
  - Thất bại do hết hàng (`INSUFFICIENT_STOCK`): Hiển thị cảnh báo màu đỏ với tên sản phẩm thiếu và số lượng tồn hiện có.

---

### Màn hình 3: Quản lý Kho hàng (`frontend/pages/inventory.html`)
- **Dữ liệu hiển thị:**
  - Bảng danh mục sản phẩm thiết bị điện tử: Mã SP, SKU, Tên, Danh mục, Giá bán (VNĐ), Số lượng tồn, Đơn vị.
  - Cảnh báo badge màu cam/đỏ nếu tồn kho `<= 5` cái hoặc `= 0` cái.
  - Tab "Lịch sử biến động kho": Xem lịch sử xuất/nhập kho.
  - Modal "Nhập thêm hàng": Chọn sản phẩm, số lượng nhập, lý do.
- **API cần gọi:**
  - Tải danh sách: `GET /api/products?page=1&page_size=20&search=`
  - Nhập hàng: `POST /api/inventory/import`
    ```json
    {
      "product_id": "SP001",
      "quantity": 20,
      "operation_id": "IMPORT-" + Date.now(),
      "reason": "Nhập kho đợt mới"
    }
    ```
  - Xem lịch sử kho: `GET /api/inventory/movements?page=1&page_size=20`

---

### Màn hình 4: Quản lý Hóa đơn (`frontend/pages/invoices.html`)
- **Dữ liệu hiển thị:**
  - Danh sách hóa đơn: Mã hóa đơn, Mã đơn hàng, Tên khách hàng, Tổng tiền, Trạng thái thanh toán (`UNPAID` / `PAID`), Ngày phát hành, Ngày thanh toán.
  - Bộ lọc: "Tất cả", "Chưa thanh toán", "Đã thanh toán".
- **API cần gọi:**
  - `GET /api/invoices?page=1&page_size=20&payment_status=UNPAID`
  - Xem chi tiết: `GET /api/invoices/{invoice_id}`

---

### Màn hình 5: Quản lý Thanh toán (`frontend/pages/payments.html`)
- **Dữ liệu hiển thị:**
  - Danh sách lịch sử các giao dịch thanh toán đã thực hiện.
  - Biểu mẫu "Xác nhận thanh toán giả lập":
    - Chọn hóa đơn chưa thanh toán từ dropdown.
    - Nhập số tiền thanh toán (mặc định điền đúng bằng tổng tiền hóa đơn).
    - Chọn phương thức: `BANK_TRANSFER` (Chuyển khoản) hoặc `CASH` (Tiền mặt).
    - Nhập mã giao dịch / biên lai: Ví dụ `TXN-VCB-001`.
- **API gọi khi bấm xác nhận:**
  - `POST /api/payments/confirm`
    ```json
    {
      "invoice_id": "INV001",
      "transaction_code": "TXN-DEMO-" + Date.now(),
      "amount": 500000,
      "payment_method": "BANK_TRANSFER"
    }
    ```
- **Xử lý phản hồi:**
  - Nếu thành công: Báo "Xác nhận thanh toán thành công", hóa đơn liên quan tự động chuyển sang `PAID`.
  - Nếu sai số tiền (`PAYMENT_AMOUNT_MISMATCH`): Báo lỗi "Số tiền thanh toán không khớp với hóa đơn".
  - Nếu trùng mã giao dịch (`DUPLICATE_TRANSACTION`): Báo lỗi "Mã giao dịch đã tồn tại".

---

### Màn hình 6: Nhật ký Tích hợp (`frontend/pages/integration-logs.html`)
- **Dữ liệu hiển thị:**
  - Bảng theo dõi tương tác API giữa các dịch vụ: Thời gian, Correlation ID, Phân hệ nguồn, Phân hệ đích, Thao tác, Endpoint, HTTP Status, Thời gian xử lý (`ms`), Kết quả (`SUCCESS` / `FAILED`).
  - Nút xem chi tiết payload gửi (`request_payload`) và phản hồi (`response_payload`) dạng JSON đẹp mắt.
  - Tab "Trạng thái Saga Workflow": Theo dõi các quy trình đặt hàng và thanh toán.
- **API cần gọi:**
  - `GET /api/integration/logs?page=1&page_size=20`
  - `GET /api/integration/workflows`

---

### Màn hình 7: Kiểm thử và Trình diễn Hệ thống
- Tích hợp các nút hành động kiểm thử nhanh dành cho buổi bảo vệ bài tập lớn:
  - Nút "Test đặt hàng thành công": Tự động điền sản phẩm còn nhiều tồn (`SP001`).
  - Nút "Test đặt hàng thất bại do hết kho": Tự động chọn sản phẩm hết hàng (`SP009` tồn 0).
  - Nút "Test trùng mã giao dịch thanh toán": Gửi lại mã giao dịch đã sử dụng.
  - Hiển thị trực quan luồng đi của dữ liệu qua các phân hệ.

---

## 4. Dữ liệu Giả lập (Mock Data) để Phát triển Offline
Nếu Backend chưa khởi động, bạn có thể sử dụng các file JSON mẫu đặt tại thư mục:
`docs/mock_data/`
- `dashboard.json`: Mẫu cho màn hình Dashboard.
- `customers.json`: Mẫu danh sách khách hàng.
- `products.json`: Mẫu danh mục sản phẩm.
- `orders.json`: Mẫu đơn hàng.
- `invoices.json`: Mẫu hóa đơn.
- `payments.json`: Mẫu giao dịch thanh toán.
- `integration_logs.json`: Mẫu nhật ký tích hợp.
- `errors.json`: Mẫu các cấu trúc lỗi để thiết kế giao diện cảnh báo.
