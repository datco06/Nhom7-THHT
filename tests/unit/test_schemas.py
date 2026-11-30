"""
test_schemas.py – Bộ kiểm thử Pydantic Schemas và Hợp đồng Dữ liệu (Nhiệm vụ 03).

Kiểm tra:
    - Request hợp lệ và thiếu trường bắt buộc.
    - Ràng buộc số lượng > 0, giá tiền >= 0.
    - Danh sách sản phẩm rỗng bị từ chối.
    - Enum hợp lệ và không hợp lệ.
    - Cấu trúc Envelope ApiResponse và ErrorResponse.
    - Toàn bộ Mock Data trong docs/mock_data/ khớp chính xác với Pydantic Schemas.
    - Tính hợp lệ cú pháp của OpenAPI YAML và Postman Collection JSON.
"""

import json
from pathlib import Path
import pytest
from pydantic import ValidationError

from backend.common.constants import (
    OrderStatus,
    StockMovementType,
    InvoicePaymentStatus,
    InvoiceStatus,
    PaymentMethod,
    PaymentStatus,
    ErrorCode,
)
from backend.common.schemas import (
    ApiResponse,
    ErrorResponse,
    PaginationMeta,
    PaginatedData,
)
from backend.sales_service.schemas import (
    CustomerCreate,
    CustomerUpdate,
    CustomerResponse,
    OrderItemCreate,
    OrderItemResponse,
    OrderCreate,
    OrderResponse,
    OrderStatusUpdate,
)
from backend.inventory_service.schemas import (
    ProductCreate,
    ProductUpdate,
    ProductResponse,
    StockCheckRequest,
    StockCheckItem,
    StockImportRequest,
    StockExportRequest,
)
from backend.invoice_service.schemas import (
    InvoiceCreate,
    InvoiceResponse,
    InvoicePaymentStatusUpdate,
)
from backend.payment_service.schemas import (
    PaymentConfirmRequest,
    PaymentResponse,
)
from backend.integration_service.schemas import (
    PlaceOrderRequest,
    PlaceOrderItem,
    ConfirmPaymentRequest,
    DashboardSummaryResponse,
    IntegrationLogResponse,
    WorkflowStateResponse,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


# ---------------------------------------------------------------------------
# 1. SALES SCHEMAS VALIDATION
# ---------------------------------------------------------------------------

def test_customer_create_valid():
    cust = CustomerCreate(name="Nguyễn Văn A", phone="0912345678", email="a@example.com")
    assert cust.name == "Nguyễn Văn A"


def test_customer_create_missing_name():
    with pytest.raises(ValidationError):
        CustomerCreate(phone="0912345678")


def test_order_item_create_invalid_quantity():
    # Số lượng = 0 bị từ chối
    with pytest.raises(ValidationError):
        OrderItemCreate(product_id="SP001", quantity=0)

    # Số lượng âm bị từ chối
    with pytest.raises(ValidationError):
        OrderItemCreate(product_id="SP001", quantity=-5)


def test_order_create_empty_items():
    # Danh sách mặt hàng không được rỗng
    with pytest.raises(ValidationError):
        OrderCreate(customer_id="KH001", items=[])


def test_order_status_enum():
    update = OrderStatusUpdate(status=OrderStatus.CONFIRMED)
    assert update.status == "CONFIRMED"

    with pytest.raises(ValidationError):
        OrderStatusUpdate(status="INVALID_STATUS")


# ---------------------------------------------------------------------------
# 2. INVENTORY SCHEMAS VALIDATION
# ---------------------------------------------------------------------------

def test_product_create_negative_price():
    with pytest.raises(ValidationError):
        ProductCreate(sku="SKU1", name="Chuột", price=-100, stock_quantity=10)


def test_product_create_negative_stock():
    with pytest.raises(ValidationError):
        ProductCreate(sku="SKU1", name="Chuột", price=100, stock_quantity=-5)


def test_stock_import_invalid_quantity():
    with pytest.raises(ValidationError):
        StockImportRequest(product_id="SP001", quantity=0, operation_id="OP001")


# ---------------------------------------------------------------------------
# 3. PAYMENT SCHEMAS VALIDATION
# ---------------------------------------------------------------------------

def test_payment_confirm_invalid_amount():
    with pytest.raises(ValidationError):
        PaymentConfirmRequest(
            invoice_id="INV001",
            transaction_code="TXN001",
            amount=0,
            payment_method=PaymentMethod.CASH,
        )


def test_payment_method_enum():
    req = PaymentConfirmRequest(
        invoice_id="INV001",
        transaction_code="TXN001",
        amount=100000,
        payment_method=PaymentMethod.BANK_TRANSFER,
    )
    assert req.payment_method == "BANK_TRANSFER"

    with pytest.raises(ValidationError):
        PaymentConfirmRequest(
            invoice_id="INV001",
            transaction_code="TXN001",
            amount=100000,
            payment_method="BITCOIN",  # Không hỗ trợ
        )


# ---------------------------------------------------------------------------
# 4. ENVELOPE SCHEMAS VALIDATION
# ---------------------------------------------------------------------------

def test_api_response_envelope():
    resp = ApiResponse[dict](
        success=True,
        message="Lấy dữ liệu thành công",
        data={"order_id": "ORD001"},
        correlation_id="CORR-123",
    )
    assert resp.success is True
    assert resp.data["order_id"] == "ORD001"


def test_error_response_envelope():
    err = ErrorResponse(
        success=False,
        message="Số lượng vượt quá tồn kho",
        error={"code": ErrorCode.INSUFFICIENT_STOCK.value, "details": {"available": 5}},
        correlation_id="CORR-123",
    )
    assert err.success is False
    assert err.error.code == "INSUFFICIENT_STOCK"


# ---------------------------------------------------------------------------
# 5. MOCK DATA PARSING VALIDATION
# ---------------------------------------------------------------------------

def test_mock_data_customers():
    file_path = PROJECT_ROOT / "docs" / "mock_data" / "customers.json"
    assert file_path.exists()
    with open(file_path, encoding="utf-8") as f:
        data = json.load(f)
    envelope = ApiResponse[PaginatedData[CustomerResponse]].model_validate(data)
    assert envelope.success is True
    assert len(envelope.data.items) == 5


def test_mock_data_products():
    file_path = PROJECT_ROOT / "docs" / "mock_data" / "products.json"
    assert file_path.exists()
    with open(file_path, encoding="utf-8") as f:
        data = json.load(f)
    envelope = ApiResponse[PaginatedData[ProductResponse]].model_validate(data)
    assert envelope.success is True
    assert len(envelope.data.items) == 10


def test_mock_data_orders():
    file_path = PROJECT_ROOT / "docs" / "mock_data" / "orders.json"
    assert file_path.exists()
    with open(file_path, encoding="utf-8") as f:
        data = json.load(f)
    envelope = ApiResponse[PaginatedData[OrderResponse]].model_validate(data)
    assert envelope.success is True
    assert len(envelope.data.items) == 2


def test_mock_data_invoices():
    file_path = PROJECT_ROOT / "docs" / "mock_data" / "invoices.json"
    assert file_path.exists()
    with open(file_path, encoding="utf-8") as f:
        data = json.load(f)
    envelope = ApiResponse[PaginatedData[InvoiceResponse]].model_validate(data)
    assert envelope.success is True
    assert len(envelope.data.items) == 2


def test_mock_data_payments():
    file_path = PROJECT_ROOT / "docs" / "mock_data" / "payments.json"
    assert file_path.exists()
    with open(file_path, encoding="utf-8") as f:
        data = json.load(f)
    envelope = ApiResponse[PaginatedData[PaymentResponse]].model_validate(data)
    assert envelope.success is True
    assert len(envelope.data.items) == 1


def test_mock_data_integration_logs():
    file_path = PROJECT_ROOT / "docs" / "mock_data" / "integration_logs.json"
    assert file_path.exists()
    with open(file_path, encoding="utf-8") as f:
        data = json.load(f)
    envelope = ApiResponse[PaginatedData[IntegrationLogResponse]].model_validate(data)
    assert envelope.success is True
    assert len(envelope.data.items) == 4


def test_mock_data_workflow_states():
    file_path = PROJECT_ROOT / "docs" / "mock_data" / "workflow_states.json"
    assert file_path.exists()
    with open(file_path, encoding="utf-8") as f:
        data = json.load(f)
    envelope = ApiResponse[PaginatedData[WorkflowStateResponse]].model_validate(data)
    assert envelope.success is True
    assert len(envelope.data.items) == 2


def test_mock_data_errors():
    file_path = PROJECT_ROOT / "docs" / "mock_data" / "errors.json"
    assert file_path.exists()
    with open(file_path, encoding="utf-8") as f:
        data = json.load(f)
    for err_name, err_payload in data.items():
        err_obj = ErrorResponse.model_validate(err_payload)
        assert err_obj.success is False
        assert err_obj.error.code in [e.value for e in ErrorCode]


# ---------------------------------------------------------------------------
# 6. OPENAPI AND POSTMAN SYNTAX VALIDATION
# ---------------------------------------------------------------------------

def test_openapi_public_syntax():
    file_path = PROJECT_ROOT / "docs" / "openapi_public.yaml"
    assert file_path.exists()
    content = file_path.read_text(encoding="utf-8")
    assert "openapi: 3.0.3" in content
    assert "/api/orders" in content
    assert "/api/dashboard/summary" in content


def test_postman_collection_syntax():
    file_path = PROJECT_ROOT / "postman" / "MiniERP_API.postman_collection.json"
    assert file_path.exists()
    with open(file_path, encoding="utf-8") as f:
        data = json.load(f)
    assert "info" in data
    assert "item" in data
    assert data["info"]["name"] == "MiniERP API Collection"


def test_postman_environment_syntax():
    file_path = PROJECT_ROOT / "postman" / "MiniERP_Environment.postman_environment.json"
    assert file_path.exists()
    with open(file_path, encoding="utf-8") as f:
        data = json.load(f)
    assert "values" in data
    keys = {v["key"] for v in data["values"]}
    assert "integration_url" in keys
    assert "sales_url" in keys
    assert "inventory_url" in keys
    assert "invoice_url" in keys
    assert "payment_url" in keys
