"""
models.py – Định nghĩa thực thể dữ liệu và DDL Schema cho Inventory Service.

Trách nhiệm:
    - Định nghĩa các hằng số DDL (CREATE TABLE, CREATE INDEX) cho stock.db.
    - Cung cấp mô hình dữ liệu (Dataclass) đại diện cho Product, StockMovement.
    - Đảm bảo CHECK constraint không cho phép tồn kho âm, giá âm.
"""

from dataclasses import dataclass
from typing import Optional


# =============================================================================
# DDL SCHEMA (SQLite)
# =============================================================================

CREATE_PRODUCTS_TABLE = """
CREATE TABLE IF NOT EXISTS products (
    product_id TEXT PRIMARY KEY,
    sku TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    category TEXT,
    description TEXT,
    price INTEGER NOT NULL CHECK (price >= 0),
    stock_quantity INTEGER NOT NULL CHECK (stock_quantity >= 0),
    unit TEXT,
    image_url TEXT,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""

CREATE_STOCK_MOVEMENTS_TABLE = """
CREATE TABLE IF NOT EXISTS stock_movements (
    movement_id TEXT PRIMARY KEY,
    operation_id TEXT UNIQUE NOT NULL,
    product_id TEXT NOT NULL,
    order_id TEXT,
    movement_type TEXT NOT NULL CHECK (
        movement_type IN ('IMPORT', 'EXPORT', 'RESTORE', 'ADJUSTMENT')
    ),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    stock_before INTEGER NOT NULL CHECK (stock_before >= 0),
    stock_after INTEGER NOT NULL CHECK (stock_after >= 0),
    reason TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (product_id) REFERENCES products (product_id) ON DELETE RESTRICT
);
"""

CREATE_INVENTORY_INDEXES = [
    "CREATE INDEX IF NOT EXISTS idx_products_sku ON products (sku);",
    "CREATE INDEX IF NOT EXISTS idx_stock_movements_product_id ON stock_movements (product_id);",
    "CREATE INDEX IF NOT EXISTS idx_stock_movements_order_id ON stock_movements (order_id);",
    "CREATE INDEX IF NOT EXISTS idx_stock_movements_movement_type ON stock_movements (movement_type);",
    "CREATE INDEX IF NOT EXISTS idx_stock_movements_created_at ON stock_movements (created_at);",
]


# =============================================================================
# DATA ENTITIES (Dataclass)
# =============================================================================

@dataclass
class Product:
    product_id: str
    sku: str
    name: str
    price: int
    stock_quantity: int
    category: Optional[str] = None
    description: Optional[str] = None
    unit: Optional[str] = None
    image_url: Optional[str] = None
    is_active: int = 1
    created_at: str = ""
    updated_at: str = ""


@dataclass
class StockMovement:
    movement_id: str
    operation_id: str
    product_id: str
    movement_type: str
    quantity: int
    stock_before: int
    stock_after: int
    order_id: Optional[str] = None
    reason: Optional[str] = None
    created_at: str = ""
