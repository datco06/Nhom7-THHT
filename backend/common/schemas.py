"""
schemas.py – Pydantic schemas chuẩn hóa cấu trúc Envelope và Phân trang toàn hệ thống.

Trách nhiệm:
    - Định nghĩa cấu trúc ApiResponse chuẩn: { success, message, data, correlation_id }.
    - Định nghĩa cấu trúc ErrorResponse chuẩn: { success, message, error: { code, details }, correlation_id }.
    - Định nghĩa cấu trúc phân trang PaginatedData và PaginationMeta.
"""

from typing import Any, Generic, TypeVar, Optional
from pydantic import BaseModel, Field

T = TypeVar("T")


class PaginationMeta(BaseModel):
    """Metadata thông tin phân trang chuẩn hóa."""
    page: int = Field(default=1, ge=1, description="Số thứ tự trang hiện tại (từ 1)")
    page_size: int = Field(default=20, ge=1, le=100, description="Số bản ghi trên mỗi trang (tối đa 100)")
    total_items: int = Field(default=0, ge=0, description="Tổng số bản ghi khả dụng")
    total_pages: int = Field(default=0, ge=0, description="Tổng số trang khả dụng")


class PaginatedData(BaseModel, Generic[T]):
    """Cấu trúc dữ liệu danh sách có phân trang."""
    items: list[T] = Field(default_factory=list, description="Danh sách các bản ghi trong trang")
    pagination: PaginationMeta = Field(description="Thông tin phân trang")


class ApiResponse(BaseModel, Generic[T]):
    """Cấu trúc Envelope chuẩn hóa cho toàn bộ Response thành công của MiniERP."""
    success: bool = Field(default=True, description="Trạng thái thực thi thành công hay thất bại")
    message: str = Field(default="Thao tác thành công", description="Thông điệp phản hồi bằng tiếng Việt")
    data: Optional[T] = Field(default=None, description="Dữ liệu trả về (Object, Array hoặc Null)")
    correlation_id: Optional[str] = Field(default=None, description="Mã truy vết xuyên suốt phiên giao dịch")


class ErrorDetail(BaseModel):
    """Chi tiết lỗi nghiệp vụ theo chuẩn hệ thống."""
    code: str = Field(description="Mã lỗi chuẩn hóa từ ErrorCode (ví dụ: INSUFFICIENT_STOCK)")
    details: Optional[dict[str, Any]] = Field(default=None, description="Chi tiết ngữ cảnh phát sinh lỗi (nếu có)")


class ErrorResponse(BaseModel):
    """Cấu trúc Envelope chuẩn hóa cho toàn bộ Response lỗi của MiniERP."""
    success: bool = Field(default=False, description="Luôn là false khi có lỗi")
    message: str = Field(description="Thông báo lỗi dành cho người dùng viết bằng tiếng Việt")
    error: ErrorDetail = Field(description="Chi tiết mã lỗi để Frontend xử lý theo kịch bản")
    correlation_id: Optional[str] = Field(default=None, description="Mã truy vết xuyên suốt phiên giao dịch")
