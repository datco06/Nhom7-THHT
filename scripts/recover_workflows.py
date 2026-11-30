"""
scripts/recover_workflows.py – Công cụ vận hành khôi phục workflow bị gián đoạn.

Cách dùng:
    python scripts/recover_workflows.py --list
    python scripts/recover_workflows.py --dry-run
    python scripts/recover_workflows.py --workflow-id WF-12345678
    python scripts/recover_workflows.py --limit 10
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
from backend.integration_service.services import list_workflows
from backend.integration_service.workflows.recovery import (
    recover_all_incomplete,
    recover_workflow_by_id,
)


async def main() -> None:
    parser = argparse.ArgumentParser(description="Công cụ khôi phục workflow MiniERP")
    parser.add_argument("--list", action="store_true", help="Liệt kê các workflow đang RUNNING/COMPENSATING")
    parser.add_argument("--dry-run", action="store_true", help="Chỉ kiểm tra, không thực thi khôi phục")
    parser.add_argument("--workflow-id", type=str, help="Khôi phục một workflow cụ thể")
    parser.add_argument("--limit", type=int, default=20, help="Giới hạn số workflow khôi phục")
    args = parser.parse_args()

    if args.list or args.dry_run:
        running = list_workflows(page=1, page_size=args.limit, status="RUNNING")
        compensating = list_workflows(page=1, page_size=args.limit, status="COMPENSATING")
        items = (running if isinstance(running, list) else []) + (
            compensating if isinstance(compensating, list) else []
        )
        print(json.dumps({"pending_recovery_count": len(items), "workflows": items}, ensure_ascii=False, indent=2))
        return

    await client_manager.startup()
    try:
        if args.workflow_id:
            result = await recover_workflow_by_id(args.workflow_id)
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            results = await recover_all_incomplete()
            print(json.dumps({"recovered_count": len(results[: args.limit]), "results": results[: args.limit]}, ensure_ascii=False, indent=2))
    finally:
        await client_manager.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
