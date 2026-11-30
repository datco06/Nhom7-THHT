# Hướng dẫn Thiết lập và Vận hành Cơ sở Dữ liệu – MiniERP

> Tài liệu hướng dẫn chi tiết cách khởi tạo, kiểm tra, nạp dữ liệu mẫu và sao lưu cho toàn bộ 5 cơ sở dữ liệu SQLite trong hệ thống MiniERP.

---

## 1. Vị trí và Cấu trúc File Cơ sở Dữ liệu

Toàn bộ database SQLite mặc định được lưu trữ trong thư mục `backend/data/`:

```text
backend/data/
├── sales.db          # Dữ liệu khách hàng, đơn hàng (Sales Service)
├── stock.db          # Danh mục sản phẩm, biến động kho (Inventory Service)
├── invoice.db        # Hóa đơn bán hàng (Invoice Service)
├── payment.db        # Giao dịch thanh toán (Payment Service)
└── integration.db    # Nhật ký tích hợp, trạng thái workflow (Integration Service)
```

> **Lưu ý quan trọng về Git:**
> Toàn bộ các file `.db`, `.db-wal`, `.db-shm` đã được khai báo trong `.gitignore`. Tuyệt đối không commit file database lên GitHub. Thư mục `backend/data/` được giữ lại trên Git nhờ file `.gitkeep`.

---

## 2. Hướng dẫn Khởi tạo Database

### Cách 1: Khởi tạo toàn bộ bằng script tự động (Khuyến nghị)
Chạy script `init_databases.py` để tạo cấu trúc 9 bảng và toàn bộ index cho cả 5 cơ sở dữ liệu:

```bash
# macOS / Linux
python3 scripts/init_databases.py

# Windows
python scripts\init_databases.py
```

*Script này có tính Idempotent: Bạn có thể chạy nhiều lần mà không làm mất hoặc ghi đè dữ liệu đang có.*

### Cách 2: Khởi tạo tự động thông qua FastAPI Lifespan
Khi khởi động từng dịch vụ hoặc toàn bộ hệ thống bằng:
```bash
python start.py
```
Cơ chế `lifespan` trong file `main.py` của từng dịch vụ sẽ tự động kiểm tra và khởi tạo schema tương ứng nếu database chưa tồn tại.

---

## 3. Hướng dẫn Nạp Dữ liệu Mẫu (Seeding)

Dự án cung cấp script `scripts/seed_data.py` nạp sẵn 5 khách hàng mẫu và 10 sản phẩm thiết bị điện tử:

```bash
# macOS / Linux
python3 scripts/seed_data.py

# Windows
python scripts\seed_data.py
```

### Đặc tính an toàn của script Seed:
- **Chống trùng lặp:** Kiểm tra sự tồn tại của `customer_id`, `product_id`, `sku` trước khi chèn.
- **Bảo toàn số lượng tồn kho:** Nếu sản phẩm đã tồn tại, script sẽ bỏ qua và **không đặt lại** `stock_quantity`, tránh làm sai lệch dữ liệu sau khi đã chạy các bài test xuất kho.
- **Không sinh dữ liệu giả:** Không tự ý tạo đơn hàng, hóa đơn hay thanh toán giả lập.

---

## 4. Kiểm tra Cơ sở Dữ liệu

### 4.1. Kiểm tra qua Endpoint `/ready` (HTTP)
Mỗi dịch vụ cung cấp endpoint `/ready` để kiểm tra khả năng truy cập database thực tế:

```bash
curl http://127.0.0.1:8000/ready   # Integration Service
curl http://127.0.0.1:8001/ready   # Sales Service
curl http://127.0.0.1:8002/ready   # Inventory Service
curl http://127.0.0.1:8003/ready   # Invoice Service
curl http://127.0.0.1:8004/ready   # Payment Service
```
**Kết quả mong đợi:** Mã HTTP `200` kèm JSON:
```json
{
  "service": "sales_service",
  "status": "ready",
  "database": "connected",
  "version": "0.1.0"
}
```

### 4.2. Kiểm tra trực tiếp bằng CLI `sqlite3`
```bash
# Xem danh sách bảng trong Sales Service
sqlite3 backend/data/sales.db ".tables"

# Xem danh sách sản phẩm mẫu trong Inventory Service
sqlite3 backend/data/stock.db "SELECT product_id, sku, name, price, stock_quantity FROM products;"
```

---

## 5. Chạy Bộ Kiểm thử Kỹ thuật Tầng Dữ liệu (Pytest)

Chạy bộ 16 bài kiểm thử toàn diện được viết riêng cho tầng cơ sở dữ liệu:

```bash
pytest tests/unit/test_database.py -v
```

Bộ kiểm thử sử dụng thư mục tạm (`tmp_path`) nên hoàn toàn không ảnh hưởng đến dữ liệu phát triển trong `backend/data/`.

---

## 6. Xử lý Sự cố & Nguyên tắc Sao lưu Dữ liệu

### 6.1. Xử lý lỗi "database is locked"
- Mọi kết nối đã được cấu hình `PRAGMA busy_timeout = 5000;` để chờ khóa tối đa 5 giây.
- Nếu gặp lỗi khóa kéo dài, kiểm tra xem có tiến trình nào đang mở file SQLite mà không đóng kết nối không.

### 6.2. Nguyên tắc sao lưu trước khi thay đổi Schema
Trước khi thay đổi cấu trúc bảng hoặc can thiệp dữ liệu lớn:
1. Dừng các dịch vụ đang chạy (`Ctrl+C`).
2. Sao chép toàn bộ thư mục `backend/data/` sang thư mục lưu trữ tạm:
   ```bash
   cp -r backend/data backend/data_backup_$(date +%Y%m%d_%H%M%S)
   ```
3. Sau khi kiểm tra schema mới an toàn, có thể dọn dẹp thư mục backup.
