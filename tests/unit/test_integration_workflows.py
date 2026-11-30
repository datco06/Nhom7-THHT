"""
Unit tests cho Integration Service:
- Idempotency (compute_request_hash, reserve/complete, conflict, in-progress)
- Order workflow (happy path, compensation khi tạo hóa đơn thất bại)
- Payment workflow (happy path, sai số tiền)
- Recovery workflow (khôi phục workflow dở dang)
"""

from unittest.mock import patch

import pytest

from backend.common.exceptions import (
    BadGatewayException,
    IdempotencyConflictException,
    PaymentAmountMismatchException,
    WorkflowFailedException,
    WorkflowInProgressException,
)
from backend.integration_service.database import init_db
from backend.integration_service.schemas import (
    ConfirmPaymentRequest,
    PlaceOrderItem,
    PlaceOrderRequest,
)
from backend.integration_service.services import (
    complete_idempotency,
    reserve_idempotency,
)
from backend.integration_service.workflows.order_workflow import execute_place_order
from backend.integration_service.workflows.payment_workflow import execute_confirm_payment
from backend.integration_service.workflows.recovery import recover_all_incomplete


@pytest.fixture(autouse=True)
def temp_integration_db(tmp_path, monkeypatch):
    from backend.integration_service.config import settings

    monkeypatch.setattr(settings, "database_dir", str(tmp_path))
    init_db()
    yield tmp_path / "integration.db"


def test_idempotency_reserve_and_replay():
    payload = {"customer_id": "1", "items": [{"product_id": "1", "quantity": 2}]}

    cached = reserve_idempotency("key-1", "PLACE_ORDER", payload)
    assert cached is None

    # In-progress conflict
    with pytest.raises(WorkflowInProgressException):
        reserve_idempotency("key-1", "PLACE_ORDER", payload)

    # Complete and replay
    complete_idempotency("key-1", "PLACE_ORDER", 201, {"success": True, "data": {"order_id": "10"}})
    replay = reserve_idempotency("key-1", "PLACE_ORDER", payload)
    assert replay == (201, {"success": True, "data": {"order_id": "10"}})

    # Different payload with same key -> 409 Conflict
    other_payload = {"customer_id": "2", "items": []}
    with pytest.raises(IdempotencyConflictException):
        reserve_idempotency("key-1", "PLACE_ORDER", other_payload)


@pytest.mark.asyncio
async def test_order_workflow_happy_path():
    payload = PlaceOrderRequest(
        customer_id="1",
        items=[PlaceOrderItem(product_id="10", quantity=2)],
        note="Giao nhanh",
    )

    async def fake_call_service(
        target_service, method, endpoint, operation, correlation_id, **kwargs
    ):
        if target_service == "sales_service" and endpoint == "/internal/customers/1":
            return {"data": {"customer_id": "1", "name": "Nguyen Van A", "is_active": True}}
        if target_service == "inventory_service" and endpoint.endswith("/check"):
            return {
                "data": {
                    "is_all_sufficient": True,
                    "results": [
                        {
                            "product_id": "10",
                            "product_name": "Laptop",
                            "unit_price": 15000000.0,
                            "requested_quantity": 2,
                            "available_quantity": 10,
                            "is_sufficient": True,
                        }
                    ],
                }
            }
        if target_service == "sales_service" and endpoint == "/internal/orders" and method == "POST":
            return {"data": {"order_id": "ORD-101", "total_amount": 30000000.0, "status": "PENDING"}}
        if target_service == "inventory_service" and endpoint.endswith("/export"):
            return {"data": {"exported": True}}
        if target_service == "invoice_service" and endpoint == "/internal/invoices":
            return {
                "data": {
                    "invoice_id": "INV-201",
                    "total_amount": 30000000.0,
                    "invoice_status": "UNPAID",
                    "payment_status": "UNPAID",
                }
            }
        if target_service == "sales_service" and (endpoint.endswith("/confirm") or endpoint.endswith("/status")):
            return {
                "data": {
                    "order_id": "ORD-101",
                    "customer_id": "1",
                    "total_amount": 30000000.0,
                    "status": "CONFIRMED",
                    "items": [{"product_id": "10", "quantity": 2, "unit_price": 15000000.0}],
                    "created_at": "2026-11-30T10:00:00Z",
                }
            }
        raise AssertionError(f"Unexpected call: {target_service} {method} {endpoint}")

    with patch(
        "backend.integration_service.workflows.order_workflow.call_service",
        side_effect=fake_call_service,
    ):
        status_code, body = await execute_place_order(
            payload=payload, correlation_id="corr-happy", idempotency_key="idem-happy"
        )

    assert status_code == 201
    assert body["success"] is True
    assert body["data"]["order_id"] == "ORD-101"
    assert body["data"]["invoice"]["invoice_id"] == "INV-201"

    # Replay with same idempotency key should return cached response
    status_code_2, body_2 = await execute_place_order(
        payload=payload, correlation_id="corr-happy-2", idempotency_key="idem-happy"
    )
    assert status_code_2 == 201
    assert body_2 == body


@pytest.mark.asyncio
async def test_order_workflow_compensates_on_invoice_failure():
    payload = PlaceOrderRequest(
        customer_id="1",
        items=[PlaceOrderItem(product_id="10", quantity=2)],
    )
    calls = []

    async def fake_call_service(
        target_service, method, endpoint, operation, correlation_id, **kwargs
    ):
        calls.append((target_service, method, endpoint))
        if target_service == "sales_service" and endpoint == "/internal/customers/1":
            return {"data": {"customer_id": "1", "name": "Nguyen Van A", "is_active": True}}
        if target_service == "inventory_service" and endpoint.endswith("/check"):
            return {
                "data": {
                    "is_all_sufficient": True,
                    "results": [
                        {
                            "product_id": "10",
                            "product_name": "Laptop",
                            "unit_price": 100000.0,
                            "requested_quantity": 2,
                            "available_quantity": 10,
                            "is_sufficient": True,
                        }
                    ],
                }
            }
        if target_service == "sales_service" and endpoint == "/internal/orders" and method == "POST":
            return {"data": {"order_id": "ORD-102", "total_amount": 200000.0, "status": "PENDING"}}
        if target_service == "inventory_service" and endpoint.endswith("/export"):
            return {"data": {"exported": True}}
        if target_service == "invoice_service" and endpoint == "/internal/invoices":
            raise BadGatewayException("invoice_service", "Invoice service down")
        if target_service == "inventory_service" and endpoint.endswith("/import"):
            return {"data": {"imported": True}}
        if target_service == "sales_service" and (endpoint.endswith("/cancel") or endpoint.endswith("/status")):
            return {"data": {"order_id": "ORD-102", "status": "CANCELLED"}}
        raise AssertionError(f"Unexpected call: {target_service} {method} {endpoint}")

    with (
        patch(
            "backend.integration_service.workflows.order_workflow.call_service",
            side_effect=fake_call_service,
        ),
        patch(
            "backend.integration_service.workflows.compensation.call_service",
            side_effect=fake_call_service,
        ),
    ):
        with pytest.raises(WorkflowFailedException):
            await execute_place_order(
                payload=payload, correlation_id="corr-comp", idempotency_key="idem-comp"
            )

    assert any(
        c[0] == "inventory_service" and c[2] not in ("/internal/stock/check", "/internal/stock/export")
        for c in calls
    )
    assert any(c[0] == "sales_service" and c[1] == "PATCH" and c[2].endswith("/status") for c in calls)


@pytest.mark.asyncio
async def test_payment_workflow_happy_and_amount_mismatch():
    payload = ConfirmPaymentRequest(
        invoice_id="INV-201",
        amount=500000.0,
        payment_method="BANK_TRANSFER",
        transaction_code="TXN-001",
    )

    async def fake_call_service(
        target_service, method, endpoint, operation, correlation_id, **kwargs
    ):
        if target_service == "invoice_service" and endpoint == "/internal/invoices/INV-201":
            return {
                "data": {
                    "invoice_id": "INV-201",
                    "order_id": "ORD-101",
                    "invoice_status": "UNPAID",
                    "payment_status": "UNPAID",
                    "total_amount": 500000.0,
                }
            }
        if target_service == "payment_service" and endpoint == "/internal/payments/confirm":
            return {
                "data": {
                    "payment_id": "PAY-301",
                    "transaction_code": "TXN-001",
                    "payment_status": "SUCCESS",
                    "amount": 500000.0,
                    "confirmed_at": "2026-11-30T10:00:00Z",
                }
            }
        if target_service == "invoice_service" and endpoint.endswith("/payment-status"):
            return {"data": {"invoice_id": "INV-201", "payment_status": "PAID", "invoice_status": "PAID"}}
        if target_service == "sales_service" and (endpoint.endswith("/complete") or endpoint.endswith("/status")):
            return {"data": {"order_id": "ORD-101", "status": "COMPLETED"}}
        raise AssertionError(f"Unexpected call: {target_service} {method} {endpoint}")

    with patch(
        "backend.integration_service.workflows.payment_workflow.call_service",
        side_effect=fake_call_service,
    ):
        status_code, body = await execute_confirm_payment(
            payload=payload, correlation_id="corr-pay", idempotency_key="idem-pay"
        )

    assert status_code == 200
    assert body["data"]["payment_status"] == "PAID"
    assert body["data"]["invoice_status"] == "PAID"

    # Amount mismatch
    bad_payload = ConfirmPaymentRequest(
        invoice_id="INV-201",
        amount=100.0,
        payment_method="CASH",
        transaction_code="TXN-BAD",
    )
    with patch(
        "backend.integration_service.workflows.payment_workflow.call_service",
        side_effect=fake_call_service,
    ):
        with pytest.raises(PaymentAmountMismatchException):
            await execute_confirm_payment(
                payload=bad_payload, correlation_id="corr-pay-bad"
            )


@pytest.mark.asyncio
async def test_recovery_workflow_empty_returns_empty_list():
    results = await recover_all_incomplete()
    assert results == []
