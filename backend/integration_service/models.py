"""
models.py – Định nghĩa thực thể dữ liệu và DDL Schema cho Integration Service.

Trách nhiệm:
    - Định nghĩa các hằng số DDL (CREATE TABLE, CREATE INDEX) cho integration.db.
    - Cung cấp mô hình dữ liệu (Dataclass) cho IntegrationLog và WorkflowState.
    - Đảm bảo lưu vết correlation_id phục vụ truy vết phân tán và quản lý trạng thái workflow.
"""

from dataclasses import dataclass
from typing import Optional


# =============================================================================
# DDL SCHEMA (SQLite)
# =============================================================================

CREATE_INTEGRATION_LOGS_TABLE = """
CREATE TABLE IF NOT EXISTS integration_logs (
    log_id TEXT PRIMARY KEY,
    correlation_id TEXT NOT NULL,
    order_id TEXT,
    invoice_id TEXT,
    source_service TEXT NOT NULL,
    target_service TEXT NOT NULL,
    operation TEXT NOT NULL,
    http_method TEXT NOT NULL,
    endpoint TEXT NOT NULL,
    request_payload TEXT,
    response_payload TEXT,
    http_status INTEGER,
    duration_ms INTEGER CHECK (duration_ms IS NULL OR duration_ms >= 0),
    status TEXT NOT NULL CHECK (status IN ('SUCCESS', 'FAILED', 'TIMEOUT')),
    error_message TEXT,
    created_at TEXT NOT NULL
);
"""

CREATE_WORKFLOW_STATES_TABLE = """
CREATE TABLE IF NOT EXISTS workflow_states (
    workflow_id TEXT PRIMARY KEY,
    correlation_id TEXT UNIQUE NOT NULL,
    order_id TEXT NOT NULL,
    invoice_id TEXT,
    workflow_type TEXT NOT NULL,
    current_step TEXT NOT NULL,
    status TEXT NOT NULL CHECK (
        status IN ('PENDING', 'RUNNING', 'COMPLETED', 'FAILED', 'COMPENSATING', 'COMPENSATED')
    ),
    retry_count INTEGER NOT NULL DEFAULT 0 CHECK (retry_count >= 0),
    last_error TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""

CREATE_IDEMPOTENCY_RECORDS_TABLE = """
CREATE TABLE IF NOT EXISTS idempotency_records (
    idempotency_key TEXT NOT NULL,
    endpoint TEXT NOT NULL,
    request_hash TEXT NOT NULL,
    workflow_id TEXT,
    status TEXT NOT NULL CHECK (status IN ('IN_PROGRESS', 'COMPLETED', 'FAILED')),
    response_status INTEGER,
    response_body TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (idempotency_key, endpoint)
);
"""

CREATE_INTEGRATION_INDEXES = [
    "CREATE INDEX IF NOT EXISTS idx_int_logs_correlation_id ON integration_logs (correlation_id);",
    "CREATE INDEX IF NOT EXISTS idx_int_logs_order_id ON integration_logs (order_id);",
    "CREATE INDEX IF NOT EXISTS idx_int_logs_invoice_id ON integration_logs (invoice_id);",
    "CREATE INDEX IF NOT EXISTS idx_int_logs_status ON integration_logs (status);",
    "CREATE INDEX IF NOT EXISTS idx_int_logs_created_at ON integration_logs (created_at);",
    "CREATE INDEX IF NOT EXISTS idx_wf_states_correlation_id ON workflow_states (correlation_id);",
    "CREATE INDEX IF NOT EXISTS idx_wf_states_order_id ON workflow_states (order_id);",
    "CREATE INDEX IF NOT EXISTS idx_wf_states_status ON workflow_states (status);",
    "CREATE INDEX IF NOT EXISTS idx_wf_states_created_at ON workflow_states (created_at);",
]


# =============================================================================
# DATA ENTITIES (Dataclass)
# =============================================================================

@dataclass
class IntegrationLog:
    log_id: str
    correlation_id: str
    source_service: str
    target_service: str
    operation: str
    http_method: str
    endpoint: str
    status: str
    created_at: str
    order_id: Optional[str] = None
    invoice_id: Optional[str] = None
    request_payload: Optional[str] = None
    response_payload: Optional[str] = None
    http_status: Optional[int] = None
    duration_ms: Optional[int] = None
    error_message: Optional[str] = None


@dataclass
class WorkflowState:
    workflow_id: str
    correlation_id: str
    order_id: str
    workflow_type: str
    current_step: str
    status: str
    created_at: str
    updated_at: str
    invoice_id: Optional[str] = None
    retry_count: int = 0
    last_error: Optional[str] = None
