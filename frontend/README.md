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
├── css/                    # Stylesheet
├── js/                     # JavaScript modules
└── assets/
    ├── images/
    └── icons/
```

## Quy tắc Frontend

1. Frontend chỉ gọi API tại `http://127.0.0.1:8000` (Integration Service).
2. Không dùng framework JavaScript (React/Vue/Angular) nếu chưa được thống nhất.
3. Không hiển thị dữ liệu giả để tạo cảm giác hệ thống đã hoàn thiện.
4. Xử lý rõ ràng khi API không phản hồi (loading state, error state).

## Trạng thái hiện tại

🟡 **Khởi tạo** – Chỉ có bộ khung HTML placeholder. Chờ Thành viên 2 phát triển.
