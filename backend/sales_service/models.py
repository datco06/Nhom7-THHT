"""
models.py – Định nghĩa thực thể dữ liệu và DDL Schema cho Sales Service.

Trách nhiệm:
    - Định nghĩa các hằng số DDL (CREATE TABLE, CREATE INDEX) cho sales.db.
    - Cung cấp mô hình dữ liệu (Dataclass) đại diện cho Customer, Order, OrderItem.
    - Đảm bảo tuân thủ đầy đủ ràng buộc khóa ngoại, CHECK constraint và index.
"""

from dataclasses import dataclass
from typing import Optional


# =============================================================================
# DDL SCHEMA (SQLite)
# =============================================================================

CREATE_CUSTOMERS_TABLE = """
CREATE TABLE IF NOT EXISTS customers (
    customer_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    phone TEXT,
    email TEXT,
    address TEXT,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""

CREATE_ORDERS_TABLE = """
CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL,
    total_amount INTEGER NOT NULL CHECK (total_amount >= 0),
    status TEXT NOT NULL CHECK (
        status IN ('PENDING', 'PROCESSING', 'CONFIRMED', 'REJECTED', 'CANCELLED', 'COMPLETED', 'FAILED')
    ),
    note TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers (customer_id) ON DELETE RESTRICT
);
"""

CREATE_ORDER_ITEMS_TABLE = """
CREATE TABLE IF NOT EXISTS order_items (
    item_id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id TEXT NOT NULL,
    product_id TEXT NOT NULL,
    product_name TEXT NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price INTEGER NOT NULL CHECK (unit_price >= 0),
    subtotal INTEGER NOT NULL CHECK (subtotal >= 0 AND subtotal = quantity * unit_price),
    created_at TEXT NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders (order_id) ON DELETE CASCADE
);
"""

CREATE_SALES_INDEXES = [
    "CREATE INDEX IF NOT EXISTS idx_orders_customer_id ON orders (customer_id);",
    "CREATE INDEX IF NOT EXISTS idx_orders_status ON orders (status);",
    "CREATE INDEX IF NOT EXISTS idx_orders_created_at ON orders (created_at);",
    "CREATE INDEX IF NOT EXISTS idx_order_items_order_id ON order_items (order_id);",
    "CREATE INDEX IF NOT EXISTS idx_order_items_product_id ON order_items (product_id);",
]


# =============================================================================
# DATA ENTITIES (Dataclass)
# =============================================================================

@dataclass
class Customer:
    customer_id: str
    name: str
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    is_active: int = 1
    created_at: str = ""
    updated_at: str = ""


@dataclass
class Order:
    order_id: str
    customer_id: str
    total_amount: int
    status: str
    note: Optional[str] = None
    created_at: str = ""
    updated_at: str = ""


@dataclass
class OrderItem:
    item_id: Optional[int]
    order_id: str
    product_id: str
    product_name: str
    quantity: int
    unit_price: int
    subtotal: int
    created_at: str = ""
