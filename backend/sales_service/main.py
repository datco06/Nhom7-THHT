"""
main.py – Điểm khởi động của Sales Service.

Trách nhiệm:
    - Khởi tạo FastAPI application cho Sales Service.
    - Quản lý vòng đời (lifespan) khởi tạo database.
    - Đăng ký Exception Handlers chuẩn hóa ErrorResponse.
    - Đăng ký router nghiệp vụ từ routes.py.
    - Cung cấp endpoint kiểm tra trạng thái (/, /health, /ready).
    - Chạy độc lập trên port 8001.

Khởi động:
    uvicorn backend.sales_service.main:app --port 8001 --reload

Swagger UI:
    http://127.0.0.1:8001/docs
"""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.common.exceptions import register_exception_handlers

from .config import settings
from .database import init_db, is_ready
from .routes import router

logger = logging.getLogger("sales_service")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Quản lý vòng đời: Tự động khởi tạo database khi khởi động."""
    try:
        init_db()
        logger.info("Sales Service database initialized successfully.")
    except Exception as exc:
        logger.error(f"Failed to initialize Sales Service database: {exc}")
    yield


app = FastAPI(
    title="MiniERP – Sales Service",
    description=(
        "Phân hệ Quản lý Bán hàng của hệ thống MiniERP.\n\n"
        "Chịu trách nhiệm quản lý khách hàng, đơn hàng và chi tiết đơn hàng.\n\n"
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
        "service": "sales_service",
        "status": "running",
        "version": settings.app_version,
    }


@app.get("/health", tags=["status"])
async def health():
    """Endpoint kiểm tra sức khỏe tiến trình (liveness probe)."""
    return {
        "service": "sales_service",
        "status": "running",
        "version": settings.app_version,
    }


@app.get("/ready", tags=["status"])
async def ready():
    """Endpoint kiểm tra tính sẵn sàng phục vụ và kết nối database (readiness probe)."""
    if is_ready():
        return {
            "service": "sales_service",
            "status": "ready",
            "database": "connected",
            "version": settings.app_version,
        }
    raise HTTPException(
        status_code=503,
        detail={
            "service": "sales_service",
            "status": "not_ready",
            "database": "disconnected",
        },
    )
