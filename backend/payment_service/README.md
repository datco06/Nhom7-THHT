# Payment Service

## Giới thiệu

Payment Service là phân hệ **Quản lý Thanh toán** của hệ thống MiniERP.

**Trách nhiệm:**
- Tiếp nhận và ghi nhận xác nhận thanh toán.
- Thông báo cho Invoice Service sau khi thanh toán thành công.
- Lưu trữ dữ liệu tại `backend/data/payment.db`.

**Chủ sở hữu dữ liệu:** Bảng `payments`.

## Thông tin kỹ thuật

| Thuộc tính | Giá trị |
|---|---|
| Framework | FastAPI |
| Port mặc định | 8004 |
| Database | SQLite (payment.db) |
| Swagger UI | http://127.0.0.1:8004/docs |

## Khởi động dịch vụ

```bash
uvicorn backend.payment_service.main:app --port 8004 --reload
```

## Trạng thái hiện tại

🟡 **Khởi tạo** – FastAPI app đã sẵn sàng. Chưa triển khai nghiệp vụ.
