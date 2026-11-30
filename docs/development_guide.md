# Hướng dẫn Phát triển – MiniERP

> **Dành cho:** Toàn bộ thành viên nhóm.

## 1. Thiết lập môi trường

### Yêu cầu

- Python 3.11+
- Git
- VS Code (khuyến nghị)
- Postman (cho Thành viên 3)

### Cài đặt

```bash
# 1. Clone repo
git clone https://github.com/datco06/Nhom7-THHT.git
cd Nhom7-THHT

# 2. Tạo môi trường ảo
python3 -m venv .venv          # macOS/Linux
python  -m venv .venv          # Windows

# 3. Kích hoạt môi trường ảo
source .venv/bin/activate      # macOS/Linux
.venv\Scripts\activate         # Windows

# 4. Cài thư viện
pip install -r backend/requirements.txt

# 5. Tạo file .env
cp .env.example .env
```

## 2. Khởi động dự án

```bash
# Khởi động toàn bộ hệ thống
python start.py

# Hoặc khởi động từng dịch vụ riêng
uvicorn backend.integration_service.main:app --port 8000 --reload
uvicorn backend.sales_service.main:app --port 8001 --reload
uvicorn backend.inventory_service.main:app --port 8002 --reload
uvicorn backend.invoice_service.main:app --port 8003 --reload
uvicorn backend.payment_service.main:app --port 8004 --reload

# Frontend
python -m http.server 3000 --directory frontend --bind 127.0.0.1
```

## 3. Cấu trúc module Backend

Mỗi phân hệ có cấu trúc:

```
service_name/
├── __init__.py          # Package marker
├── main.py              # FastAPI app + health endpoints
├── config.py            # Pydantic settings (đọc .env)
├── database.py          # SQLite connection management
├── models.py            # Mô tả cấu trúc bảng (tài liệu)
├── schemas.py           # Pydantic request/response schemas
├── routes.py            # FastAPI APIRouter (endpoints)
├── services.py          # Business logic layer
└── README.md
```

## 4. Quy tắc lập trình

### Python

- Sử dụng **type hints** cho tất cả hàm.
- Mọi hàm phải có **docstring** mô tả trách nhiệm.
- Không để logic nghiệp vụ trong `routes.py`; logic phải ở `services.py`.
- Không hardcode URL, port hoặc đường dẫn file; đọc từ `config.py`.
- Sử dụng `pathlib.Path` thay vì string concatenation cho đường dẫn.

### Git

- Mỗi feature/fix commit riêng; không gộp nhiều thứ vào một commit.
- Commit message theo chuẩn: `feat(phân-hệ): mô tả ngắn`.
- Pull request trước khi merge vào `main`.

### API

- Tất cả response phải theo chuẩn envelope từ `common/responses.py`.
- HTTP status code phải chính xác (201 khi tạo mới, 404 khi không tìm thấy, v.v.).

## 5. Chạy kiểm thử

```bash
# Chạy toàn bộ bài kiểm thử
pytest tests/

# Chạy với output chi tiết
pytest tests/ -v

# Chạy kiểm thử cụ thể
pytest tests/unit/test_sales.py -v
```

## 6. Lưu ý môi trường

- File `.env` không được commit lên Git.
- Database (`.db`) không được commit lên Git.
- Môi trường ảo (`.venv/`) không được commit lên Git.
- Chỉ `.env.example` được commit để hướng dẫn cấu hình.

## 7. Các vấn đề thường gặp

### Port đang bị chiếm

```bash
# macOS/Linux: tìm tiến trình đang dùng port 8001
lsof -i :8001
kill -9 <PID>

# Windows
netstat -ano | findstr :8001
taskkill /PID <PID> /F
```

### Import error khi chạy uvicorn

Đảm bảo chạy từ thư mục gốc dự án (nơi có `start.py`), không phải từ bên trong thư mục `backend/`.

### Pydantic validation error

Kiểm tra file `.env` và đảm bảo các biến môi trường có kiểu dữ liệu đúng (PORT phải là số nguyên).
