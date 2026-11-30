"""
main.py – Điểm khởi động của Payment Service.

Trách nhiệm:
    - Khởi tạo FastAPI application cho Payment Service.
    - Quản lý vòng đời (lifespan) khởi tạo database payment.db.
    - Đăng ký router nghiệp vụ từ routes.py.
    - Cung cấp endpoint kiểm tra trạng thái (/, /health, /ready).
    - Chạy độc lập trên port 8004.

Khởi động:
    uvicorn backend.payment_service.main:app --port 8004 --reload

Swagger UI:
    http://127.0.0.1:8004/docs
"""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import init_db, is_ready
from .routes import router

logger = logging.getLogger("payment_service")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Quản lý vòng đời: Tự động khởi tạo database khi khởi động."""
    try:
        init_db()
        logger.info("Payment Service database initialized successfully.")
    except Exception as exc:
        logger.error(f"Failed to initialize Payment Service database: {exc}")
    yield


app = FastAPI(
    title="MiniERP – Payment Service",
    description=(
        "Phân hệ Quản lý Thanh toán của hệ thống MiniERP.\n\n"
        "Chịu trách nhiệm tiếp nhận xác nhận thanh toán và thông báo cho Invoice Service.\n\n"
        "**Trạng thái:** Tầng dữ liệu đã sẵn sàng."
    ),
    version=settings.app_version,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:3000", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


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
    """Endpoint kiểm tra sức khỏe tiến trình (liveness probe)."""
    return {
        "service": "payment_service",
        "status": "running",
        "version": settings.app_version,
    }


@app.get("/ready", tags=["status"])
async def ready():
    """Endpoint kiểm tra tính sẵn sàng phục vụ và kết nối database (readiness probe)."""
    if is_ready():
        return {
            "service": "payment_service",
            "status": "ready",
            "database": "connected",
            "version": settings.app_version,
        }
    raise HTTPException(
        status_code=503,
        detail={
            "service": "payment_service",
            "status": "not_ready",
            "database": "disconnected",
        },
    )
