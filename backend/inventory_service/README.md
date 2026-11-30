# Inventory Service

## Giới thiệu

Inventory Service là phân hệ **Quản lý Kho hàng** của hệ thống MiniERP.

**Trách nhiệm:**
- Quản lý danh mục sản phẩm thiết bị điện tử.
- Theo dõi tồn kho và lịch sử nhập/xuất kho.
- Lưu trữ dữ liệu tại `backend/data/inventory.db`.

**Chủ sở hữu dữ liệu:** Bảng `products`, `stock_movements`.

## Thông tin kỹ thuật

| Thuộc tính | Giá trị |
|---|---|
| Framework | FastAPI |
| Port mặc định | 8002 |
| Database | SQLite (inventory.db) |
| Swagger UI | http://127.0.0.1:8002/docs |

## Khởi động dịch vụ

```bash
uvicorn backend.inventory_service.main:app --port 8002 --reload
```

## Trạng thái hiện tại

🟡 **Khởi tạo** – FastAPI app đã sẵn sàng. Chưa triển khai nghiệp vụ.
