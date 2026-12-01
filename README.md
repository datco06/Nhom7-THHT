# MiniERP – Hệ thống ERP Thu nhỏ

> **Môn học:** Nhập môn Tích hợp Hệ thống – Học viện Công nghệ Bưu chính Viễn thông (PTIT)
> **Chủ đề 08:** Tích hợp các phân hệ nghiệp vụ trong hệ thống ERP thu nhỏ
> **Trạng thái:** 🟡 `Project Initialization` – Khởi tạo dự án (v0.1.0)

---

## Giới thiệu đề tài

MiniERP là hệ thống ERP thu nhỏ phục vụ doanh nghiệp kinh doanh **thiết bị điện tử**, tích hợp bốn phân hệ nghiệp vụ hoạt động độc lập và phối hợp với nhau thông qua một **Integration Service** trung tâm.

## Mục tiêu

- Xây dựng kiến trúc microservice đơn giản bằng Python/FastAPI.
- Minh họa mô hình tích hợp **Hub & Spoke** trong thực tiễn.
- Áp dụng kiến trúc **Three-Tier Architecture** (Presentation – Business Logic – Data).
- Đảm bảo các phân hệ có thể phát triển, kiểm thử và khởi động **độc lập**.

## Công nghệ sử dụng

| Thành phần | Công nghệ |
|---|---|
| Backend | Python 3.11+, FastAPI |
| ASGI Server | Uvicorn |
| Frontend | HTML5, CSS3, JavaScript |
| Database | SQLite (thư viện chuẩn Python) |
| HTTP Client | HTTPX |
| Data Validation | Pydantic, pydantic-settings |
| Giao thức | HTTP / REST |
| Định dạng dữ liệu | JSON |
| Kiểm thử | Pytest, Postman |
| Quản lý mã nguồn | Git, GitHub |

## Kiến trúc tổng quan

```
Presentation Layer       Business Logic Layer              Data Layer
─────────────────        ─────────────────────────         ──────────────────
Frontend :3000    ──→    Integration Service :8000    →    integration.db
                              │
                    ┌─────────┼──────────┐
                    ↓         ↓          ↓         ↓
              Sales :8001  Inventory  Invoice   Payment
                           :8002     :8003      :8004
                    ↓         ↓          ↓         ↓
                 sales.db  inventory  invoice   payment
                            .db        .db       .db
```

**Quy tắc giao tiếp:**
- Frontend ↔ Integration Service (REST API).
- Integration Service ↔ Các phân hệ (HTTP/JSON).
- Các phân hệ **không** gọi trực tiếp database của nhau.

## Bốn phân hệ nghiệp vụ

| Phân hệ | Port | Mô tả |
|---|:---:|---|
| **Sales Service** | 8001 | Quản lý khách hàng và đơn hàng |
| **Inventory Service** | 8002 | Quản lý sản phẩm và tồn kho |
| **Invoice Service** | 8003 | Quản lý hóa đơn |
| **Payment Service** | 8004 | Quản lý thanh toán |

## Vai trò Integration Service

Integration Service là **Hub trung tâm** (mô hình Hub & Spoke):
- Tiếp nhận yêu cầu từ Frontend.
- Điều phối workflow nghiệp vụ giữa các phân hệ.
- Ghi nhật ký tích hợp (`integration.db`).
- Cung cấp endpoint kiểm tra trạng thái toàn hệ thống.

## Cấu trúc thư mục

```
MiniERP/
├── backend/
│   ├── sales_service/       # Phân hệ Bán hàng (port 8001)
│   ├── inventory_service/   # Phân hệ Kho hàng (port 8002)
│   ├── invoice_service/     # Phân hệ Hóa đơn (port 8003)
│   ├── payment_service/     # Phân hệ Thanh toán (port 8004)
│   ├── integration_service/ # Hub điều phối (port 8000)
│   ├── common/              # Hằng số, exceptions, response dùng chung
│   ├── data/                # Thư mục chứa các file .db (bị .gitignore)
│   └── requirements.txt
├── frontend/                # Giao diện người dùng (port 3000)
├── tests/                   # Kiểm thử (unit, integration, e2e)
├── postman/                 # Collection Postman
├── docs/                    # Tài liệu dự án
├── scripts/                 # Script tiện ích
├── .env.example             # Mẫu cấu hình môi trường
├── .gitignore
├── start.py                 # Script khởi động toàn bộ hệ thống
└── README.md
```

## Phân công thành viên

| Thành viên | Vai trò | Phạm vi |
|---|---|---|
| **Thành viên 1** (Nhóm trưởng) | Backend & System Integration Developer | Toàn bộ Backend, database, API, Integration Service, kiến trúc, GitHub |
| **Thành viên 2** | Frontend Developer | Giao diện người dùng, kết nối REST API |
| **Thành viên 3** | Tester | Kiểm thử API (Postman), kiểm thử tích hợp, báo cáo kiểm thử |

---

## Hướng dẫn cài đặt và khởi động

### 1. Yêu cầu hệ thống

- Python **3.11** trở lên
- Git

### 2. Clone repository

```bash
git clone https://github.com/datco06/Nhom7-THHT.git
cd Nhom7-THHT
```

### 3. Tạo môi trường ảo

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows (PowerShell):**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**Windows (Command Prompt):**
```cmd
python -m venv .venv
.venv\Scripts\activate.bat
```

### 4. Cài đặt thư viện

```bash
pip install -r backend/requirements.txt
```

### 5. Tạo file .env (tùy chọn)

```bash
cp .env.example .env
```

Chỉnh sửa `.env` nếu cần thay đổi cổng mặc định.

### 6. Khởi động toàn bộ hệ thống

```bash
python start.py
```

Script sẽ tự động:
- Kiểm tra cổng trước khi khởi động.
- Khởi động 5 dịch vụ Backend + Frontend.
- Kiểm tra `/health` của từng dịch vụ.
- Hiển thị địa chỉ truy cập.

Nhấn **Ctrl+C** để dừng toàn bộ hệ thống.

### 7. Khởi động từng dịch vụ riêng lẻ

```bash
# Integration Service
uvicorn backend.integration_service.main:app --port 8000 --reload

# Sales Service
uvicorn backend.sales_service.main:app --port 8001 --reload

# Inventory Service
uvicorn backend.inventory_service.main:app --port 8002 --reload

# Invoice Service
uvicorn backend.invoice_service.main:app --port 8003 --reload

# Payment Service
uvicorn backend.payment_service.main:app --port 8004 --reload

# Frontend (HTTP server tĩnh)
python -m http.server 3000 --directory frontend --bind 127.0.0.1
```

---

## Địa chỉ truy cập

| Dịch vụ | URL | Swagger UI |
|---|---|---|
| Frontend | http://127.0.0.1:3000 | – |
| Integration Service | http://127.0.0.1:8000 | http://127.0.0.1:8000/docs |
| Sales Service | http://127.0.0.1:8001 | http://127.0.0.1:8001/docs |
| Inventory Service | http://127.0.0.1:8002 | http://127.0.0.1:8002/docs |
| Invoice Service | http://127.0.0.1:8003 | http://127.0.0.1:8003/docs |
| Payment Service | http://127.0.0.1:8004 | http://127.0.0.1:8004/docs |

## Kiểm tra endpoint /health

```bash
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8001/health
curl http://127.0.0.1:8002/health
curl http://127.0.0.1:8003/health
curl http://127.0.0.1:8004/health
```

Kết quả mong đợi (ví dụ Sales Service):
```json
{
  "service": "sales_service",
  "status": "running",
  "version": "0.1.0"
}
```

---

## Quy định làm việc với Git

### Nhánh

| Nhánh | Mục đích |
|---|---|
| `main` | Nhánh chính – chứa phiên bản ổn định |
| `feature/backend` | Phát triển Backend (Thành viên 1) |
| `feature/frontend` | Phát triển Frontend (Thành viên 2) |

### Quy trình commit

```bash
# Thành viên 1 (Backend)
git checkout feature/backend
git add .
git commit -m "feat(sales): thêm API tạo đơn hàng"
git push origin feature/backend

# Thành viên 2 (Frontend)
git checkout feature/frontend
git add .
git commit -m "feat(ui): thiết kế trang Sales"
git push origin feature/frontend
```

### Quy ước commit message

```
feat(phân-hệ): mô tả ngắn gọn
fix(phân-hệ): mô tả ngắn gọn
docs: cập nhật tài liệu
test: thêm bài kiểm thử
```

---

## Trạng thái hiện tại

**🟡 Project Initialization** – Phiên bản v0.1.0

- ✅ Cấu trúc thư mục đã được khởi tạo
- ✅ 5 dịch vụ FastAPI đã có thể khởi động độc lập
- ✅ Endpoint `/health` hoạt động
- ✅ Frontend HTML/CSS/JavaScript đã hoàn thiện, kết nối qua Integration Service
- ✅ Tài liệu kiến trúc đã được khởi tạo
- ⏳ Logic nghiệp vụ: **Chưa triển khai** (sẽ thực hiện ở nhiệm vụ tiếp theo)
- ⏳ Database schema: **Chưa tạo**
- ✅ Giao diện hoàn chỉnh: Dashboard, bán hàng, kho, hóa đơn, thanh toán và giám sát tích hợp
