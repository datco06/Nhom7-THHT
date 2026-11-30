"""
models.py – Định nghĩa thực thể dữ liệu và DDL Schema cho Invoice Service.

Trách nhiệm:
    - Định nghĩa các hằng số DDL (CREATE TABLE, CREATE INDEX) cho invoice.db.
    - Cung cấp mô hình dữ liệu (Dataclass) đại diện cho Invoice.
    - Đảm bảo CHECK constraint:
        + Hóa đơn PAID phải có paid_at.
        + Hóa đơn CANCELLED không được có trạng thái PAID.
        + order_id là duy nhất (mỗi đơn hàng chỉ có 1 hóa đơn).
"""

from dataclasses import dataclass
from typing import Optional


# =============================================================================
# DDL SCHEMA (SQLite)
# =============================================================================

CREATE_INVOICES_TABLE = """
CREATE TABLE IF NOT EXISTS invoices (
    invoice_id TEXT PRIMARY KEY,
    order_id TEXT UNIQUE NOT NULL,
    customer_id TEXT NOT NULL,
    total_amount INTEGER NOT NULL CHECK (total_amount >= 0),
    payment_status TEXT NOT NULL DEFAULT 'UNPAID' CHECK (payment_status IN ('UNPAID', 'PAID')),
    invoice_status TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (invoice_status IN ('ACTIVE', 'CANCELLED')),
    issued_at TEXT NOT NULL,
    paid_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    CHECK ((payment_status = 'PAID' AND paid_at IS NOT NULL) OR (payment_status != 'PAID')),
    CHECK (NOT (invoice_status = 'CANCELLED' AND payment_status = 'PAID'))
);
"""

CREATE_INVOICE_INDEXES = [
    "CREATE INDEX IF NOT EXISTS idx_invoices_order_id ON invoices (order_id);",
    "CREATE INDEX IF NOT EXISTS idx_invoices_customer_id ON invoices (customer_id);",
    "CREATE INDEX IF NOT EXISTS idx_invoices_payment_status ON invoices (payment_status);",
    "CREATE INDEX IF NOT EXISTS idx_invoices_invoice_status ON invoices (invoice_status);",
    "CREATE INDEX IF NOT EXISTS idx_invoices_created_at ON invoices (created_at);",
]


# =============================================================================
# DATA ENTITIES (Dataclass)
# =============================================================================

@dataclass
class Invoice:
    invoice_id: str
    order_id: str
    customer_id: str
    total_amount: int
    issued_at: str
    payment_status: str = "UNPAID"
    invoice_status: str = "ACTIVE"
    paid_at: Optional[str] = None
    created_at: str = ""
    updated_at: str = ""
