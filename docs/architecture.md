# Kiến trúc Hệ thống MiniERP

## 1. Tổng quan

MiniERP áp dụng **Three-Tier Architecture** kết hợp mô hình **Hub & Spoke Integration**.

## 2. Three-Tier Architecture

### Tầng 1 – Presentation Layer (Giao diện)

- **Thành phần:** Frontend (HTML5, CSS3, JavaScript)
- **Cổng:** 3000
- **Vai trò:** Hiển thị giao diện, tiếp nhận yêu cầu người dùng.
- **Quy tắc:** Frontend **chỉ** giao tiếp với Integration Service. Không gọi trực tiếp các phân hệ nghiệp vụ.

### Tầng 2 – Business Logic Layer (Nghiệp vụ)

- **Thành phần:** Integration Service + 4 phân hệ nghiệp vụ.
- **Quy tắc:** Các phân hệ chạy độc lập trên cổng riêng. Dữ liệu chỉ trao đổi qua API.

### Tầng 3 – Data Layer (Dữ liệu)

- **Thành phần:** Mỗi phân hệ có file SQLite riêng.
- **Quy tắc:** Không có phân hệ nào được truy cập trực tiếp database của phân hệ khác.

## 3. Mô hình Hub & Spoke

Integration Service đóng vai trò **Hub** trung tâm:
- Nhận yêu cầu từ Frontend (Spoke: Presentation).
- Điều phối nghiệp vụ đến các phân hệ (Spoke: Sales, Inventory, Invoice, Payment).
- Tổng hợp kết quả trả về Frontend.
- Ghi nhật ký mỗi bước workflow.

## 4. Sơ đồ kiến trúc

```mermaid
flowchart TD
    FE[Frontend :3000]
    INT[Integration Service :8000]

    FE <-->|REST API| INT

    INT <-->|HTTP JSON| SALES[Sales :8001]
    INT <-->|HTTP JSON| STOCK[Inventory :8002]
    INT <-->|HTTP JSON| INV[Invoice :8003]
    INT <-->|HTTP JSON| PAY[Payment :8004]

    SALES --> SDB[(sales.db)]
    STOCK --> STDB[(inventory.db)]
    INV --> IDB[(invoice.db)]
    PAY --> PDB[(payment.db)]
    INT --> LDB[(integration.db)]
```

## 5. Phân biệt Logical vs Physical Integration

### Logical Integration (Tích hợp logic nghiệp vụ)

Mô tả **quy trình nghiệp vụ** được tích hợp:
- Tạo đơn hàng → Kiểm tra kho → Xuất kho → Tạo hóa đơn → Thanh toán.
- Integration Service điều phối toàn bộ luồng này theo thứ tự.
- Nếu một bước thất bại, workflow dừng và ghi lỗi vào log.

### Physical Integration (Tích hợp vật lý)

Mô tả **cách các dịch vụ thực sự giao tiếp**:
- Giao thức: HTTP/1.1
- Định dạng dữ liệu: JSON
- Client: HTTPX (async)
- Mỗi phân hệ là một tiến trình Python độc lập.
- Giao tiếp qua localhost với cổng cố định.

## 6. Cấu hình cổng

| Dịch vụ | Host | Port |
|---|---|:---:|
| Frontend | 127.0.0.1 | 3000 |
| Integration Service | 127.0.0.1 | 8000 |
| Sales Service | 127.0.0.1 | 8001 |
| Inventory Service | 127.0.0.1 | 8002 |
| Invoice Service | 127.0.0.1 | 8003 |
| Payment Service | 127.0.0.1 | 8004 |

## 7. Quy tắc kiến trúc bắt buộc

1. **Frontend → Integration only:** Frontend không được gọi thẳng Sales/Inventory/Invoice/Payment.
2. **No cross-database access:** Phân hệ A không được đọc/ghi database của phân hệ B.
3. **API-first communication:** Mọi dữ liệu chia sẻ giữa phân hệ phải qua REST API.
4. **Independent startup:** Mỗi phân hệ phải có khả năng khởi động riêng lẻ mà không phụ thuộc các phân hệ khác.
5. **Config via environment:** Mọi cổng và URL được đọc từ biến môi trường, không hardcode.
