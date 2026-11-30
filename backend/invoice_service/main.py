"""
main.py – Điểm khởi động của Invoice Service.

Trách nhiệm:
    - Khởi tạo FastAPI application cho Invoice Service.
    - Quản lý vòng đời (lifespan) khởi tạo database invoice.db.
    - Đăng ký Exception Handlers chuẩn hóa ErrorResponse.
    - Đăng ký router nghiệp vụ từ routes.py.
    - Cung cấp endpoint kiểm tra trạng thái (/, /health, /ready).
    - Chạy độc lập trên port 8003.

Khởi động:
    uvicorn backend.invoice_service.main:app --port 8003 --reload

Swagger UI:
    http://127.0.0.1:8003/docs
"""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.common.exceptions import register_exception_handlers

from .config import settings
from .database import init_db, is_ready
from .routes import router

logger = logging.getLogger("invoice_service")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Quản lý vòng đời: Tự động khởi tạo database khi khởi động."""
    try:
        init_db()
        logger.info("Invoice Service database initialized successfully.")
    except Exception as exc:
        logger.error(f"Failed to initialize Invoice Service database: {exc}")
    yield


app = FastAPI(
    title="MiniERP – Invoice Service",
    description=(
        "Phân hệ Quản lý Hóa đơn của hệ thống MiniERP.\n\n"
        "Chịu trách nhiệm tạo và quản lý hóa đơn sau khi đơn hàng được xác nhận.\n\n"
        "**Trạng thái:** Đã hoàn thiện Internal API."
    ),
    version=settings.app_version,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Đăng ký handler lỗi chuẩn hóa toàn cục
register_exception_handlers(app)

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
        "service": "invoice_service",
        "status": "running",
        "version": settings.app_version,
    }


@app.get("/health", tags=["status"])
async def health():
    """Endpoint kiểm tra sức khỏe tiến trình (liveness probe)."""
    return {
        "service": "invoice_service",
        "status": "running",
        "version": settings.app_version,
    }


@app.get("/ready", tags=["status"])
async def ready():
    """Endpoint kiểm tra tính sẵn sàng phục vụ và kết nối database (readiness probe)."""
    if is_ready():
        return {
            "service": "invoice_service",
            "status": "ready",
            "database": "connected",
            "version": settings.app_version,
        }
    raise HTTPException(
        status_code=503,
        detail={
            "service": "invoice_service",
            "status": "not_ready",
            "database": "disconnected",
        },
    )
