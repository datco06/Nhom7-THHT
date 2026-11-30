# Invoice Service

## Giới thiệu

Invoice Service là phân hệ **Quản lý Hóa đơn** của hệ thống MiniERP.

**Trách nhiệm:**
- Tạo hóa đơn từ đơn hàng đã được xác nhận.
- Quản lý trạng thái hóa đơn (unpaid → paid).
- Lưu trữ dữ liệu tại `backend/data/invoice.db`.

**Chủ sở hữu dữ liệu:** Bảng `invoices`.

## Thông tin kỹ thuật

| Thuộc tính | Giá trị |
|---|---|
| Framework | FastAPI |
| Port mặc định | 8003 |
| Database | SQLite (invoice.db) |
| Swagger UI | http://127.0.0.1:8003/docs |

## Khởi động dịch vụ

```bash
uvicorn backend.invoice_service.main:app --port 8003 --reload
```

## Trạng thái hiện tại

🟡 **Khởi tạo** – FastAPI app đã sẵn sàng. Chưa triển khai nghiệp vụ.
