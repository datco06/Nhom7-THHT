"""
services.py – Logic nghiệp vụ của Inventory Service.

Trách nhiệm:
    - Chứa toàn bộ logic xử lý nghiệp vụ quản lý kho hàng.
    - Được gọi từ routes.py; không được gọi trực tiếp từ bên ngoài.
    - Tương tác với database thông qua database.py.

Các chức năng dự kiến (chưa triển khai):
    - create_product(payload)       – Thêm sản phẩm mới vào danh mục.
    - get_product(product_id)       – Lấy thông tin sản phẩm.
    - list_products()               – Lấy danh sách sản phẩm.
    - check_stock(product_id, qty)  – Kiểm tra xem có đủ tồn kho không.
    - export_stock(product_id, qty, order_id) – Xuất kho, ghi stock_movement.
    - import_stock(product_id, qty, note)     – Nhập kho, ghi stock_movement.

Lưu ý:
    - Chưa triển khai trong giai đoạn này.
    - Inventory Service là chủ sở hữu DUY NHẤT của dữ liệu tồn kho.
    - Chỉ Inventory Service được ghi trực tiếp vào inventory.db.
"""


# =============================================================================
# Các hàm nghiệp vụ sẽ được triển khai ở nhiệm vụ tiếp theo
# =============================================================================

# def check_stock(product_id: int, quantity: int) -> dict:
#     """
#     Kiểm tra xem có đủ tồn kho không.
#     Returns: {"product_id": int, "available": int, "sufficient": bool}
#     """
#     ...

# def export_stock(product_id: int, quantity: int, order_id: int) -> dict:
#     """
#     Xuất kho: giảm stock_qty và ghi stock_movement.
#     Raise InsufficientStockException nếu không đủ hàng.
#     """
#     ...
