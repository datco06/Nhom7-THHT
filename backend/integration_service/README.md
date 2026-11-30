# Integration Service

## Giới thiệu

Integration Service là **Hub trung tâm** của hệ thống MiniERP theo mô hình Hub & Spoke.

**Trách nhiệm:**
- Tiếp nhận yêu cầu từ Frontend.
- Điều phối workflow nghiệp vụ giữa các phân hệ.
- Ghi nhật ký tích hợp vào `backend/data/integration.db`.
- Cung cấp endpoint kiểm tra trạng thái toàn hệ thống.

**Lưu ý quan trọng:**
- Frontend chỉ được giao tiếp với Integration Service, **không** gọi trực tiếp các phân hệ khác.
- Integration Service **không** sở hữu dữ liệu nghiệp vụ; chỉ lưu nhật ký giao tiếp.

## Thông tin kỹ thuật

| Thuộc tính | Giá trị |
|---|---|
| Framework | FastAPI |
| Port mặc định | 8000 |
| Database | SQLite (integration.db) – chỉ lưu logs |
| Swagger UI | http://127.0.0.1:8000/docs |

## Khởi động dịch vụ

```bash
uvicorn backend.integration_service.main:app --port 8000 --reload
```

## Cấu trúc module

| File | Trách nhiệm |
|---|---|
| `main.py` | FastAPI app, health endpoints |
| `config.py` | Cấu hình, URL của tất cả phân hệ |
| `database.py` | Kết nối integration.db |
| `schemas.py` | Pydantic schemas |
| `routes.py` | API endpoints (workflow triggers) |
| `workflow.py` | Điều phối quy trình nghiệp vụ |
| `api_client.py` | HTTP client gọi các phân hệ |
| `integration_logger.py` | Ghi nhật ký tích hợp |

## Trạng thái hiện tại

🟡 **Khởi tạo** – FastAPI app đã sẵn sàng. Chưa triển khai workflow nghiệp vụ.
