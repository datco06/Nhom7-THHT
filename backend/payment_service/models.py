"""
models.py – Định nghĩa thực thể dữ liệu và DDL Schema cho Payment Service.

Trách nhiệm:
    - Định nghĩa các hằng số DDL (CREATE TABLE, CREATE INDEX) cho payment.db.
    - Cung cấp mô hình dữ liệu (Dataclass) đại diện cho Payment.
    - Đảm bảo CHECK constraint:
        + Giao dịch SUCCESS phải có confirmed_at.
        + transaction_code là duy nhất.
    - Sử dụng Unique Partial Index để bảo đảm mỗi hóa đơn chỉ có tối đa 1 giao dịch SUCCESS.
"""

from dataclasses import dataclass
from typing import Optional


# =============================================================================
# DDL SCHEMA (SQLite)
# =============================================================================

CREATE_PAYMENTS_TABLE = """
CREATE TABLE IF NOT EXISTS payments (
    payment_id TEXT PRIMARY KEY,
    transaction_code TEXT UNIQUE NOT NULL,
    invoice_id TEXT NOT NULL,
    order_id TEXT,
    amount INTEGER NOT NULL CHECK (amount > 0),
    payment_method TEXT NOT NULL CHECK (payment_method IN ('CASH', 'BANK_TRANSFER')),
    status TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'SUCCESS', 'FAILED')),
    failure_reason TEXT,
    confirmed_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    CHECK ((status = 'SUCCESS' AND confirmed_at IS NOT NULL) OR (status != 'SUCCESS'))
);
"""

CREATE_PAYMENT_INDEXES = [
    "CREATE INDEX IF NOT EXISTS idx_payments_transaction_code ON payments (transaction_code);",
    "CREATE INDEX IF NOT EXISTS idx_payments_invoice_id ON payments (invoice_id);",
    "CREATE INDEX IF NOT EXISTS idx_payments_order_id ON payments (order_id);",
    "CREATE INDEX IF NOT EXISTS idx_payments_status ON payments (status);",
    "CREATE INDEX IF NOT EXISTS idx_payments_created_at ON payments (created_at);",
    # Unique partial index: Mỗi invoice_id chỉ được có tối đa 1 giao dịch SUCCESS
    "CREATE UNIQUE INDEX IF NOT EXISTS uq_payments_invoice_success ON payments (invoice_id) WHERE status = 'SUCCESS';",
]


# =============================================================================
# DATA ENTITIES (Dataclass)
# =============================================================================

@dataclass
class Payment:
    payment_id: str
    transaction_code: str
    invoice_id: str
    amount: int
    payment_method: str
    status: str = "PENDING"
    order_id: Optional[str] = None
    failure_reason: Optional[str] = None
    confirmed_at: Optional[str] = None
    created_at: str = ""
    updated_at: str = ""
