"""
scripts/check_consistency.py – Công cụ kiểm tra tính nhất quán dữ liệu (chỉ đọc).

Cách dùng:
    python scripts/check_consistency.py --order-id ORD-12345678
    python scripts/check_consistency.py --limit 20
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.integration_service.api_client import client_manager
from backend.integration_service.reconciliation import reconcile_order, reconcile_system


async def main() -> None:
    parser = argparse.ArgumentParser(description="Công cụ đối soát dữ liệu MiniERP (chỉ đọc)")
    parser.add_argument("--order-id", type=str, help="Kiểm tra một đơn hàng cụ thể")
    parser.add_argument("--limit", type=int, default=20, help="Số đơn hàng tối đa khi quét hệ thống")
    args = parser.parse_args()

    await client_manager.startup()
    try:
        if args.order_id:
            result = await reconcile_order(args.order_id)
        else:
            result = await reconcile_system(limit=args.limit)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    finally:
        await client_manager.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
