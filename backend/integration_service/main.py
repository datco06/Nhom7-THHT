"""
main.py – Điểm khởi động của Integration Service.

Trách nhiệm:
    - Khởi tạo FastAPI application cho Integration Service.
    - Quản lý vòng đời (lifespan) khởi tạo database integration.db.
    - Đăng ký router tích hợp từ routes.py.
    - Cung cấp endpoint kiểm tra trạng thái (/, /health, /ready).
    - Đóng vai trò Hub trung tâm điều phối giao tiếp giữa Frontend và các phân hệ.
    - Chạy độc lập trên port 8000.

Khởi động:
    uvicorn backend.integration_service.main:app --port 8000 --reload

Swagger UI:
    http://127.0.0.1:8000/docs
"""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.common.exceptions import register_exception_handlers
from .api_client import client_manager
from .config import settings
from .database import init_db, is_ready
from .routes import router

logger = logging.getLogger("integration_service")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Quản lý vòng đời: Tự động khởi tạo database và HTTP client pool khi khởi động."""
    try:
        init_db()
        await client_manager.startup()
        logger.info("Integration Service database and HTTP client pool initialized successfully.")
    except Exception as exc:
        logger.error(f"Failed to initialize Integration Service: {exc}")
    yield
    await client_manager.shutdown()


app = FastAPI(
    title="MiniERP – Integration Service",
    description=(
        "Integration Service của hệ thống MiniERP.\n\n"
        "Đây là Hub trung tâm theo mô hình Hub & Spoke:\n"
        "- Tiếp nhận yêu cầu từ Frontend.\n"
        "- Điều phối workflow giữa Sales, Inventory, Invoice, Payment.\n"
        "- Ghi nhật ký tích hợp.\n\n"
        "**Trạng thái:** Tầng dữ liệu và điều phối đã sẵn sàng."
    ),
    version=settings.app_version,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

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
    """Endpoint gốc – xác nhận Integration Service đang chạy."""
    return {
        "service": "integration_service",
        "status": "running",
        "version": settings.app_version,
    }


@app.get("/health", tags=["status"])
async def health():
    """Endpoint kiểm tra sức khỏe tiến trình (liveness probe)."""
    return {
        "service": "integration_service",
        "status": "running",
        "version": settings.app_version,
    }


@app.get("/ready", tags=["status"])
async def ready():
    """Endpoint kiểm tra tính sẵn sàng phục vụ và kết nối database (readiness probe)."""
    if is_ready():
        return {
            "service": "integration_service",
            "status": "ready",
            "database": "connected",
            "version": settings.app_version,
        }
    raise HTTPException(
        status_code=503,
        detail={
            "service": "integration_service",
            "status": "not_ready",
            "database": "disconnected",
        },
    )
