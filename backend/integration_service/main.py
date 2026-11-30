"""
main.py – Điểm khởi động của Integration Service.

Trách nhiệm:
    - Khởi tạo FastAPI application cho Integration Service.
    - Đăng ký router tích hợp từ routes.py.
    - Cung cấp endpoint kiểm tra trạng thái (/ và /health).
    - Đóng vai trò Hub trung tâm điều phối giao tiếp giữa Frontend và các phân hệ.
    - Chạy độc lập trên port 8000.

Khởi động:
    uvicorn backend.integration_service.main:app --port 8000 --reload

Swagger UI:
    http://127.0.0.1:8000/docs
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .routes import router

# ---------------------------------------------------------------------------
# Khởi tạo FastAPI application
# ---------------------------------------------------------------------------
app = FastAPI(
    title="MiniERP – Integration Service",
    description=(
        "Integration Service của hệ thống MiniERP.\n\n"
        "Đây là Hub trung tâm theo mô hình Hub & Spoke:\n"
        "- Tiếp nhận yêu cầu từ Frontend.\n"
        "- Điều phối workflow giữa Sales, Inventory, Invoice, Payment.\n"
        "- Ghi nhật ký tích hợp.\n\n"
        "**Trạng thái:** Khởi tạo – Chưa triển khai workflow nghiệp vụ."
    ),
    version=settings.app_version,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ---------------------------------------------------------------------------
# CORS – cho phép Frontend (port 3000) gọi Integration Service
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:3000", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Đăng ký router tích hợp
# ---------------------------------------------------------------------------
app.include_router(router)


# ---------------------------------------------------------------------------
# Endpoints kiểm tra trạng thái
# ---------------------------------------------------------------------------
@app.get("/", tags=["status"])
async def root():
    """Endpoint gốc – xác nhận Integration Service đang chạy."""
    return {
        "service": "integration_service",
        "status": "running",
        "version": settings.app_version,
    }


@app.get("/health", tags=["status"])
async def health():
    """
    Endpoint kiểm tra sức khỏe Integration Service.

    Chỉ xác nhận tiến trình đang hoạt động.
    Chưa kiểm tra trạng thái các phân hệ khác trong giai đoạn này.
    """
    return {
        "service": "integration_service",
        "status": "running",
        "version": settings.app_version,
    }
