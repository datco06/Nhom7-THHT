"""
test_inventory_service.py – Kiểm thử tầng Services, Repositories, Transaction,
Hoàn kho, Idempotency và 6 Kịch bản Đồng thời bắt buộc cho Inventory Service.
"""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
import pytest
from pydantic import ValidationError

from backend.common.database_utils import get_db_connection
from backend.common.exceptions import (
    BusinessRuleException,
    DuplicateSkuException,
    IdempotencyConflictException,
    InsufficientStockException,
    OperationNotFoundException,
    ProductInactiveException,
    ProductNotFoundException,
    ValidationException,
)
from backend.inventory_service.database import init_db
from backend.inventory_service import services
from backend.inventory_service.schemas import (
    ProductCreate,
    ProductUpdate,
    SQLITE_MAX_INT,
    StockCheckItem,
    StockCheckRequest,
    StockExportItem,
    StockExportRequest,
    StockImportRequest,
    StockRestoreRequest,
)


@pytest.fixture
def stock_db(tmp_path: Path) -> Path:
    """Tạo stock.db tạm thời cho mỗi test case."""
    db_file = tmp_path / "stock.db"
    init_db(db_file)
    return db_file


def _seed_sample_products(db_path: Path) -> dict[str, dict]:
    p1 = services.create_product(
        ProductCreate(sku="SKU-001", name="Chuột Logitech", category="Phụ kiện", price=250000, stock_quantity=50),
        db_path=db_path,
    )
    p2 = services.create_product(
        ProductCreate(sku="SKU-002", name="Bàn phím cơ", category="Phụ kiện", price=850000, stock_quantity=30),
        db_path=db_path,
    )
    p3 = services.create_product(
        ProductCreate(sku="SKU-009", name="Cáp HDMI", category="Cáp", price=120000, stock_quantity=0),
        db_path=db_path,
    )
    p4 = services.create_product(
        ProductCreate(sku="SKU-010", name="Loa PC", category="Âm thanh", price=550000, stock_quantity=5),
        db_path=db_path,
    )
    return {"SP1": p1, "SP2": p2, "SP0": p3, "SPLOW": p4}


# =============================================================================
# 1. KIỂM THỬ QUẢN LÝ SẢN PHẨM
# =============================================================================

def test_product_crud_and_initial_stock_movement(stock_db: Path):
    # Tạo mới có tồn kho đầu kỳ 50 -> phải tự động ghi 1 bản ghi IMPORT
    p1 = services.create_product(
        ProductCreate(sku="LOGI-01", name="Chuột không dây", category="Phụ kiện", price=250000, stock_quantity=50),
        db_path=stock_db,
    )
    assert p1["product_id"].startswith("SP-")
    assert p1["stock_quantity"] == 50
    assert p1["stock_status"] == "IN_STOCK"

    mvs, total_mv = services.list_movements(product_id=p1["product_id"], db_path=stock_db)
    assert total_mv == 1
    assert mvs[0]["movement_type"] == "IMPORT"
    assert mvs[0]["stock_before"] == 0
    assert mvs[0]["stock_after"] == 50

    # Từ chối trùng SKU
    with pytest.raises(DuplicateSkuException):
        services.create_product(
            ProductCreate(sku="LOGI-01", name="Chuột khác", price=100000, stock_quantity=0),
            db_path=stock_db,
        )

    # Cập nhật thông tin một phần
    updated = services.update_product(
        p1["product_id"],
        ProductUpdate(price=280000, is_active=0),
        db_path=stock_db,
    )
    assert updated["price"] == 280000
    assert updated["is_active"] == 0
    assert updated["name"] == "Chuột không dây"

    # Từ chối sửa trực tiếp stock_quantity qua ProductUpdate
    with pytest.raises(ValidationError):
        ProductUpdate(stock_quantity=999)  # type: ignore[call-arg]

    # Sản phẩm không tồn tại
    with pytest.raises(ProductNotFoundException):
        services.get_product("SP-NONE", db_path=stock_db)


def test_product_list_search_filter_pagination(stock_db: Path):
    _seed_sample_products(stock_db)

    items, total = services.list_products(page=1, page_size=2, db_path=stock_db)
    assert total == 4
    assert len(items) == 2

    # Tìm theo SKU
    by_sku, cnt = services.list_products(search="SKU-009", db_path=stock_db)
    assert cnt == 1
    assert by_sku[0]["stock_status"] == "OUT_OF_STOCK"

    # Lọc tồn kho thấp (1..5)
    low, cnt_low = services.list_products(stock_status="LOW_STOCK", db_path=stock_db)
    assert cnt_low == 1
    assert low[0]["sku"] == "SKU-010"


# =============================================================================
# 2. KIỂM THỬ KIỂM TRA TỒN KHO (READ-ONLY)
# =============================================================================

def test_check_stock_scenarios(stock_db: Path):
    prods = _seed_sample_products(stock_db)
    sp1 = prods["SP1"]["product_id"]
    sp0 = prods["SP0"]["product_id"]
    sp_low = prods["SPLOW"]["product_id"]

    # Gộp các dòng trùng product_id: 3 + 3 = 6 > 5 (SPLOW chỉ còn 5 -> không đủ!)
    res = services.check_stock(
        StockCheckRequest(
            items=[
                StockCheckItem(product_id=sp_low, quantity=3),
                StockCheckItem(product_id=sp_low, quantity=3),
                StockCheckItem(product_id=sp1, quantity=10),
                StockCheckItem(product_id=sp0, quantity=1),
            ]
        ),
        db_path=stock_db,
    )
    assert res["is_all_sufficient"] is False
    by_pid = {r["product_id"]: r for r in res["results"]}
    assert by_pid[sp_low]["requested_quantity"] == 6
    assert by_pid[sp_low]["available_quantity"] == 5
    assert by_pid[sp_low]["is_sufficient"] is False
    assert by_pid[sp1]["is_sufficient"] is True
    assert by_pid[sp1]["unit_price"] == 250000
    assert by_pid[sp0]["is_sufficient"] is False

    # Đảm bảo tồn kho không bị thay đổi và không tạo EXPORT movement
    assert services.get_product(sp1, db_path=stock_db)["stock_quantity"] == 50
    _, total_exp = services.list_movements(movement_type="EXPORT", db_path=stock_db)
    assert total_exp == 0

    # Ngừng hoạt động -> is_sufficient = False
    services.update_product(sp1, ProductUpdate(is_active=0), db_path=stock_db)
    res_inact = services.check_stock(
        StockCheckRequest(items=[StockCheckItem(product_id=sp1, quantity=1)]),
        db_path=stock_db,
    )
    assert res_inact["is_all_sufficient"] is False


# =============================================================================
# 3. KIỂM THỬ NHẬP KHO, XUẤT KHO & ROLLBACK
# =============================================================================

def test_import_and_export_multi_items_atomicity(stock_db: Path):
    prods = _seed_sample_products(stock_db)
    sp1 = prods["SP1"]["product_id"]
    sp2 = prods["SP2"]["product_id"]
    sp0 = prods["SP0"]["product_id"]

    # Nhập kho SP1: 50 + 20 = 70
    imp_res, is_new = services.import_stock(
        StockImportRequest(product_id=sp1, quantity=20, operation_id="IMP-001", reason="Nhập thêm"),
        db_path=stock_db,
    )
    assert is_new is True
    assert imp_res["movements"][0]["stock_before"] == 50
    assert imp_res["movements"][0]["stock_after"] == 70
    assert services.get_product(sp1, db_path=stock_db)["stock_quantity"] == 70

    # Xuất kho nhiều sản phẩm thất bại khi SP0 hết hàng -> rollback toàn bộ (SP1 vẫn 70, SP2 vẫn 30)
    with pytest.raises(InsufficientStockException):
        services.export_stock(
            StockExportRequest(
                operation_id="EXP-FAIL-01",
                order_id="ORD-FAIL",
                items=[
                    StockExportItem(product_id=sp1, quantity=3),
                    StockExportItem(product_id=sp2, quantity=2),
                    StockExportItem(product_id=sp0, quantity=1),
                ],
            ),
            db_path=stock_db,
        )
    assert services.get_product(sp1, db_path=stock_db)["stock_quantity"] == 70
    assert services.get_product(sp2, db_path=stock_db)["stock_quantity"] == 30
    _, cnt_fail_mv = services.list_movements(order_id="ORD-FAIL", db_path=stock_db)
    assert cnt_fail_mv == 0

    # Rollback tồn kho khi ghi stock_movements gặp lỗi giữa chừng
    with patch("backend.inventory_service.repositories.StockMovementRepository.insert_movement") as mock_ins:
        mock_ins.side_effect = [None, RuntimeError("Lỗi ghi log kho")]
        with pytest.raises(RuntimeError):
            services.export_stock(
                StockExportRequest(
                    operation_id="EXP-RB-01",
                    order_id="ORD-RB",
                    items=[
                        StockExportItem(product_id=sp1, quantity=5),
                        StockExportItem(product_id=sp2, quantity=5),
                    ],
                ),
                db_path=stock_db,
            )
    assert services.get_product(sp1, db_path=stock_db)["stock_quantity"] == 70
    assert services.get_product(sp2, db_path=stock_db)["stock_quantity"] == 30

    # Tràn số nguyên khi nhập kho
    with pytest.raises(ValidationException):
        services.import_stock(
            StockImportRequest(product_id=sp1, quantity=SQLITE_MAX_INT, operation_id="IMP-OVF"),
            db_path=stock_db,
        )


# =============================================================================
# 4. KIỂM THỬ HOÀN KHO (COMPENSATION)
# =============================================================================

def test_restore_stock_scenarios(stock_db: Path):
    prods = _seed_sample_products(stock_db)
    sp1 = prods["SP1"]["product_id"]
    sp2 = prods["SP2"]["product_id"]

    # Xuất kho 2 sản phẩm cho ORD-100: SP1 (50->47), SP2 (30->28)
    services.export_stock(
        StockExportRequest(
            operation_id="EXP-ORD100",
            order_id="ORD-100",
            items=[
                StockExportItem(product_id=sp1, quantity=3),
                StockExportItem(product_id=sp2, quantity=2),
            ],
        ),
        db_path=stock_db,
    )
    assert services.get_product(sp1, db_path=stock_db)["stock_quantity"] == 47
    assert services.get_product(sp2, db_path=stock_db)["stock_quantity"] == 28

    # Phát sinh giao dịch nhập thêm 10 cho SP1 (47->57) trước khi hoàn kho
    services.import_stock(
        StockImportRequest(product_id=sp1, quantity=10, operation_id="IMP-MID"),
        db_path=stock_db,
    )
    assert services.get_product(sp1, db_path=stock_db)["stock_quantity"] == 57

    # Hoàn kho ORD-100 -> SP1 phải tăng từ 57 lên 60 (không gán lại stock_before=50!)
    rest_res, is_new = services.restore_stock(
        StockRestoreRequest(
            operation_id="REST-ORD100",
            order_id="ORD-100",
            items=[
                StockExportItem(product_id=sp1, quantity=3),
                StockExportItem(product_id=sp2, quantity=2),
            ],
        ),
        db_path=stock_db,
    )
    assert is_new is True
    assert services.get_product(sp1, db_path=stock_db)["stock_quantity"] == 60
    assert services.get_product(sp2, db_path=stock_db)["stock_quantity"] == 30

    # Không cho hoàn kho lần 2 với operation_id mới -> vượt quá số đã xuất
    with pytest.raises(BusinessRuleException):
        services.restore_stock(
            StockRestoreRequest(
                operation_id="REST-ORD100-DUPLICATE",
                order_id="ORD-100",
                items=[StockExportItem(product_id=sp1, quantity=1)],
            ),
            db_path=stock_db,
        )

    # Không cho hoàn cho đơn hàng chưa từng xuất
    with pytest.raises(BusinessRuleException):
        services.restore_stock(
            StockRestoreRequest(
                operation_id="REST-NONE",
                order_id="ORD-NEVER-EXPORTED",
                items=[StockExportItem(product_id=sp1, quantity=1)],
            ),
            db_path=stock_db,
        )

    # Lịch sử EXPORT gốc vẫn còn nguyên vẹn
    exp_mvs, total_exp = services.list_movements(order_id="ORD-100", movement_type="EXPORT", db_path=stock_db)
    assert total_exp == 2


# =============================================================================
# 5. KIỂM THỬ 6 KỊCH BẢN ĐỒNG THỜI & CHỐNG XỬ LÝ LẶP (BẮT BUỘC MỤC 23)
# =============================================================================

def test_concurrency_scenario_1_prevent_overselling(stock_db: Path):
    """Kịch bản 1: Tồn=5, 2 request đồng thời xuất 4 -> chỉ 1 thành công, tồn cuối=1."""
    prods = _seed_sample_products(stock_db)
    sp_low = prods["SPLOW"]["product_id"]  # stock = 5

    def worker(idx: int):
        try:
            services.export_stock(
                StockExportRequest(
                    operation_id=f"EXP-OVERSALE-{idx}",
                    order_id=f"ORD-OV-{idx}",
                    items=[StockExportItem(product_id=sp_low, quantity=4)],
                ),
                db_path=stock_db,
            )
            return "OK"
        except InsufficientStockException:
            return "INSUFFICIENT"

    with ThreadPoolExecutor(max_workers=2) as ex:
        results = list(ex.map(worker, [1, 2]))

    assert results.count("OK") == 1
    assert results.count("INSUFFICIENT") == 1
    assert services.get_product(sp_low, db_path=stock_db)["stock_quantity"] == 1
    _, exp_count = services.list_movements(product_id=sp_low, movement_type="EXPORT", db_path=stock_db)
    assert exp_count == 1


def test_concurrency_scenario_2_duplicate_operation_id(stock_db: Path):
    """Kịch bản 2: Tồn=50, 2 request đồng thời cùng operation_id xuất 3 -> tồn cuối=47."""
    prods = _seed_sample_products(stock_db)
    sp1 = prods["SP1"]["product_id"]  # stock = 50

    req = StockExportRequest(
        operation_id="EXP-SAME-OP",
        order_id="ORD-SAME",
        items=[StockExportItem(product_id=sp1, quantity=3)],
    )

    def worker(_):
        return services.export_stock(req, db_path=stock_db)

    with ThreadPoolExecutor(max_workers=2) as ex:
        results = list(ex.map(worker, [1, 2]))

    new_flags = [r[1] for r in results]
    assert new_flags.count(True) == 1
    assert new_flags.count(False) == 1
    assert services.get_product(sp1, db_path=stock_db)["stock_quantity"] == 47
    _, exp_count = services.list_movements(operation_id="EXP-SAME-OP", db_path=stock_db)
    assert exp_count == 1


def test_concurrency_scenario_3_and_6_idempotency_conflict(stock_db: Path):
    """Kịch bản 3 & 6: Cùng operation_id (đơn hoặc nhiều sản phẩm) nhưng đổi nội dung -> IDEMPOTENCY_CONFLICT."""
    prods = _seed_sample_products(stock_db)
    sp1 = prods["SP1"]["product_id"]
    sp2 = prods["SP2"]["product_id"]

    services.export_stock(
        StockExportRequest(
            operation_id="EXP-MULTI-OP",
            order_id="ORD-M1",
            items=[
                StockExportItem(product_id=sp1, quantity=3),
                StockExportItem(product_id=sp2, quantity=2),
            ],
        ),
        db_path=stock_db,
    )

    # Gửi lại cùng operation_id nhưng thay đổi số lượng
    with pytest.raises(IdempotencyConflictException):
        services.export_stock(
            StockExportRequest(
                operation_id="EXP-MULTI-OP",
                order_id="ORD-M1",
                items=[
                    StockExportItem(product_id=sp1, quantity=5),
                    StockExportItem(product_id=sp2, quantity=2),
                ],
            ),
            db_path=stock_db,
        )

    assert services.get_product(sp1, db_path=stock_db)["stock_quantity"] == 47
    assert services.get_product(sp2, db_path=stock_db)["stock_quantity"] == 28


def test_concurrency_scenario_4_lookup_and_replay_after_restart(stock_db: Path):
    """Kịch bản 4: Thao tác lưu bền vững trên SQLite -> tra cứu và replay sau khi khởi động lại."""
    prods = _seed_sample_products(stock_db)
    sp1 = prods["SP1"]["product_id"]

    req = StockExportRequest(
        operation_id="EXP-PERSIST-01",
        order_id="ORD-P1",
        items=[StockExportItem(product_id=sp1, quantity=4)],
    )
    services.export_stock(req, db_path=stock_db)

    # Tra cứu theo operation_id
    op_res = services.get_operation("EXP-PERSIST-01", db_path=stock_db)
    assert op_res["operation_id"] == "EXP-PERSIST-01"
    assert op_res["movements"][0]["quantity"] == 4

    with pytest.raises(OperationNotFoundException):
        services.get_operation("OP-NOT-EXIST", db_path=stock_db)

    # Replay không trừ thêm
    _, is_new = services.export_stock(req, db_path=stock_db)
    assert is_new is False
    assert services.get_product(sp1, db_path=stock_db)["stock_quantity"] == 46


def test_concurrency_scenario_5_concurrent_restore(stock_db: Path):
    """Kịch bản 5: Hai yêu cầu hoàn kho khác operation_id đến đồng thời -> tổng hoàn không vượt số xuất."""
    prods = _seed_sample_products(stock_db)
    sp1 = prods["SP1"]["product_id"]  # 50

    services.export_stock(
        StockExportRequest(
            operation_id="EXP-FOR-REST",
            order_id="ORD-CR",
            items=[StockExportItem(product_id=sp1, quantity=3)],
        ),
        db_path=stock_db,
    )
    assert services.get_product(sp1, db_path=stock_db)["stock_quantity"] == 47

    def restore_worker(idx: int):
        try:
            services.restore_stock(
                StockRestoreRequest(
                    operation_id=f"REST-CONC-{idx}",
                    order_id="ORD-CR",
                    items=[StockExportItem(product_id=sp1, quantity=3)],
                ),
                db_path=stock_db,
            )
            return "RESTORED"
        except BusinessRuleException:
            return "REJECTED"

    with ThreadPoolExecutor(max_workers=2) as ex:
        results = list(ex.map(restore_worker, [1, 2]))

    assert results.count("RESTORED") == 1
    assert results.count("REJECTED") == 1
    assert services.get_product(sp1, db_path=stock_db)["stock_quantity"] == 50
