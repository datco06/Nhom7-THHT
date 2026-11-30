"""
main.py – Điểm khởi động của Payment Service.

Trách nhiệm:
    - Khởi tạo FastAPI application cho Payment Service.
    - Đăng ký router nghiệp vụ từ routes.py.
    - Cung cấp endpoint kiểm tra trạng thái (/ và /health).
    - Chạy độc lập trên port 8004.

Khởi động:
    uvicorn backend.payment_service.main:app --port 8004 --reload

Swagger UI:
    http://127.0.0.1:8004/docs
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .routes import router

# ---------------------------------------------------------------------------
# Khởi tạo FastAPI application
# ---------------------------------------------------------------------------
app = FastAPI(
    title="MiniERP – Payment Service",
    description=(
        "Phân hệ Quản lý Thanh toán của hệ thống MiniERP.\n\n"
        "Chịu trách nhiệm tiếp nhận xác nhận thanh toán và thông báo cho Invoice Service.\n\n"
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
        "service": "payment_service",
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
        "service": "payment_service",
        "status": "running",
        "version": settings.app_version,
    }
