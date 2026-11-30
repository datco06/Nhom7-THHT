# Sales Service

## Giới thiệu

Sales Service là phân hệ **Quản lý Bán hàng** của hệ thống MiniERP.

**Trách nhiệm:**
- Quản lý thông tin khách hàng.
- Tạo và quản lý đơn hàng.
- Lưu trữ dữ liệu tại `backend/data/sales.db`.

**Chủ sở hữu dữ liệu:** Bảng `customers`, `orders`, `order_items`.

## Thông tin kỹ thuật

| Thuộc tính | Giá trị |
|---|---|
| Framework | FastAPI |
| Port mặc định | 8001 |
| Database | SQLite (sales.db) |
| Swagger UI | http://127.0.0.1:8001/docs |

## Khởi động dịch vụ

```bash
# Từ thư mục gốc dự án
uvicorn backend.sales_service.main:app --port 8001 --reload
```

## Cấu trúc module

| File | Trách nhiệm |
|---|---|
| `main.py` | FastAPI app, health endpoints |
| `config.py` | Cấu hình từ biến môi trường |
| `database.py` | Quản lý kết nối SQLite |
| `models.py` | Mô tả cấu trúc bảng (tài liệu) |
| `schemas.py` | Pydantic schemas |
| `routes.py` | REST API endpoints |
| `services.py` | Business logic |

## Trạng thái hiện tại

🟡 **Khởi tạo** – FastAPI app đã sẵn sàng. Chưa triển khai nghiệp vụ.
