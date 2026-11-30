# Thiết Kế Tích Hợp Hệ Thống MiniERP (Hub & Spoke)

## 1. Kiến trúc tổng thể

```mermaid
flowchart LR
    FE[Frontend / Client] -->|HTTP /api/*| IG[Integration Service :8000]
    IG -->|/internal/*| SS[Sales Service :8001]
    IG -->|/internal/*| INV[Inventory Service :8002]
    IG -->|/internal/*| INV_DOC[Invoice Service :8003]
    IG -->|/internal/*| PAY[Payment Service :8004]
```

## 2. Luồng đặt hàng tích hợp (Saga Orchestration)

```mermaid
sequenceDiagram
    participant C as Client
    participant IG as Integration (:8000)
    participant SS as Sales (:8001)
    participant IV as Inventory (:8002)
    participant IN as Invoice (:8003)

    C->>IG: POST /api/orders (Idempotency-Key)
    IG->>SS: GET /internal/customers/{id}
    IG->>IV: POST /internal/stock/check
    IG->>SS: POST /internal/orders (PENDING)
    IG->>IV: POST /internal/stock/export
    IG->>IN: POST /internal/invoices
    alt Invoice tạo thành công
        IG->>SS: PATCH /internal/orders/{id}/status (CONFIRMED)
        IG-->>C: 201 Created
    else Invoice thất bại
        IG->>IV: POST /internal/stock/import (Hoàn kho)
        IG->>SS: PATCH /internal/orders/{id}/status (CANCELLED)
        IG-->>C: 500 WorkflowFailedException
    end
```

## 3. Luồng xác nhận thanh toán

1. `GET /internal/invoices/{invoice_id}`: Kiểm tra trạng thái hóa đơn và số tiền.
2. `POST /internal/payments/confirm`: Ghi nhận giao dịch thanh toán `SUCCESS`.
3. `PATCH /internal/invoices/{invoice_id}/payment-status`: Đồng bộ hóa đơn `PAID`.
4. `PATCH /internal/orders/{order_id}/status`: Chuyển đơn hàng sang `COMPLETED`.
