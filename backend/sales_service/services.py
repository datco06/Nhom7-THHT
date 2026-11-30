"""
services.py – Logic nghiệp vụ của Sales Service.

Trách nhiệm:
    - Chứa toàn bộ logic xử lý nghiệp vụ bán hàng.
    - Được gọi từ routes.py; không được gọi trực tiếp từ bên ngoài.
    - Tương tác với database thông qua database.py.
    - Giao tiếp với Inventory Service thông qua api_client khi cần.

Các chức năng dự kiến (chưa triển khai):
    - create_customer(payload)       – Tạo khách hàng mới.
    - get_customer(customer_id)      – Lấy thông tin khách hàng.
    - list_customers()               – Lấy danh sách khách hàng.
    - create_order(payload)          – Tạo đơn hàng (kiểm tra kho trước).
    - get_order(order_id)            – Lấy thông tin đơn hàng.
    - update_order_status(id, status) – Cập nhật trạng thái đơn hàng.

Lưu ý:
    - Chưa triển khai trong giai đoạn này.
    - Sales Service KHÔNG tự xuất kho; phải gọi Inventory Service qua API.
    - Mọi logic nghiệp vụ phải qua lớp này, không viết trực tiếp vào routes.
"""


# =============================================================================
# Các hàm nghiệp vụ sẽ được triển khai ở nhiệm vụ tiếp theo
# =============================================================================

# def create_customer(payload: CustomerCreate) -> dict:
#     """Tạo khách hàng mới trong database."""
#     ...

# def get_customer(customer_id: int) -> dict:
#     """Lấy thông tin khách hàng theo ID; raise ResourceNotFoundException nếu không tìm thấy."""
#     ...

# def create_order(payload: OrderCreate) -> dict:
#     """
#     Tạo đơn hàng mới.
#     1. Gọi Inventory Service kiểm tra tồn kho từng sản phẩm.
#     2. Nếu đủ hàng: lưu đơn hàng với status='confirmed'.
#     3. Nếu không đủ: raise InsufficientStockException.
#     """
#     ...
