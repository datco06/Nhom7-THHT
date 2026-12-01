# Frontend – MiniERP

## Giới thiệu

Thư mục này chứa toàn bộ giao diện người dùng của hệ thống MiniERP.

**Trách nhiệm của Thành viên 2 (Frontend Developer):**
- Phát triển giao diện từ bộ khung đã khởi tạo.
- Kết nối với Integration Service (port 8000) qua REST API.
- **Không** gọi trực tiếp các phân hệ nghiệp vụ (8001–8004).

## Khởi động Frontend

```bash
# Dùng Python HTTP server tĩnh
python -m http.server 3000 --directory frontend --bind 127.0.0.1
```

Truy cập: http://127.0.0.1:3000

## Cấu trúc thư mục

```
frontend/
├── index.html              # Trang chủ, liên kết đến các phân hệ
├── pages/
│   ├── dashboard.html      # Tổng quan hệ thống
│   ├── sales.html          # Quản lý bán hàng
│   ├── inventory.html      # Quản lý kho hàng
│   ├── invoices.html       # Quản lý hóa đơn
│   ├── payments.html       # Quản lý thanh toán
│   └── integration-logs.html # Nhật ký tích hợp
├── css/
│   └── app.css             # Giao diện dùng chung, responsive
├── js/
│   └── app.js              # API client và hành vi các màn hình
└── assets/
    ├── images/
    └── icons/
```

## Quy tắc Frontend

1. Frontend chỉ gọi API tại `http://127.0.0.1:8000` (Integration Service).
2. Không dùng framework JavaScript (React/Vue/Angular) nếu chưa được thống nhất.
3. Không hiển thị dữ liệu giả để tạo cảm giác hệ thống đã hoàn thiện.
4. Xử lý rõ ràng khi API không phản hồi (loading state, error state).

## Tính năng giao diện

- Dashboard KPI, đơn hàng gần đây và trạng thái 5 dịch vụ.
- Tạo đơn tích hợp, lọc/phân trang đơn hàng và xem chi tiết.
- Tra cứu sản phẩm, cảnh báo tồn kho, nhập hàng và lịch sử biến động.
- Lọc hóa đơn, xác nhận thanh toán và tra cứu giao dịch.
- Nhật ký tích hợp, payload request/response và trạng thái Saga workflow.
- Nút trình diễn gọi API thật cho trường hợp đặt hàng thành công, hết kho và dùng lại mã giao dịch đã tồn tại.

Khi backend chưa chạy, giao diện hiển thị trạng thái lỗi rõ ràng; dữ liệu mẫu trong `docs/mock_data/` không tự động thay thế API.

## Trạng thái

✅ Giao diện HTML/CSS/JavaScript đã kết nối Integration Service. Các thao tác nghiệp vụ yêu cầu các dịch vụ backend tương ứng đang hoạt động.
