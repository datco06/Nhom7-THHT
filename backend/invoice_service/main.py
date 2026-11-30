"""
main.py – Điểm khởi động của Invoice Service.

Trách nhiệm:
    - Khởi tạo FastAPI application cho Invoice Service.
    - Đăng ký router nghiệp vụ từ routes.py.
    - Cung cấp endpoint kiểm tra trạng thái (/ và /health).
    - Chạy độc lập trên port 8003.

Khởi động:
    uvicorn backend.invoice_service.main:app --port 8003 --reload

Swagger UI:
    http://127.0.0.1:8003/docs
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .routes import router

# ---------------------------------------------------------------------------
# Khởi tạo FastAPI application
# ---------------------------------------------------------------------------
app = FastAPI(
    title="MiniERP – Invoice Service",
    description=(
        "Phân hệ Quản lý Hóa đơn của hệ thống MiniERP.\n\n"
        "Chịu trách nhiệm tạo và quản lý hóa đơn sau khi đơn hàng được xác nhận.\n\n"
        "**Trạng thái:** Khởi tạo – Chưa triển khai nghiệp vụ."
    ),
    version=settings.app_version,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ---------------------------------------------------------------------------
# CORS
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:3000", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Đăng ký router nghiệp vụ
# ---------------------------------------------------------------------------
app.include_router(router)


# ---------------------------------------------------------------------------
# Endpoints kiểm tra trạng thái
# ---------------------------------------------------------------------------
@app.get("/", tags=["status"])
async def root():
    """Endpoint gốc – xác nhận dịch vụ đang chạy."""
    return {
        "service": "invoice_service",
        "status": "running",
        "version": settings.app_version,
    }


@app.get("/health", tags=["status"])
async def health():
    """
    Endpoint kiểm tra sức khỏe dịch vụ.

    Chỉ xác nhận tiến trình đang hoạt động.
    Chưa kiểm tra database hoặc nghiệp vụ trong giai đoạn này.
    """
    return {
        "service": "invoice_service",
        "status": "running",
        "version": settings.app_version,
    }
