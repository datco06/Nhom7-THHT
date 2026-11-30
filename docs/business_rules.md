# Quy tắc Nghiệp vụ (Business Rules) – MiniERP

> **Phiên bản:** 0.3.0 (Cập nhật chuẩn hóa theo Database Schema và API Contract)  
> **Áp dụng cho:** Toàn bộ hệ thống Backend, Integration Service và Frontend.

---

## 1. Quy tắc Kiến trúc và Dữ liệu chung

### BR-001: Phân quyền và Sở hữu dữ liệu
- Mỗi phân hệ chỉ có quyền đọc/ghi trên cơ sở dữ liệu SQLite của chính nó (`sales.db`, `stock.db`, `invoice.db`, `payment.db`, `integration.db`).
- Dữ liệu giữa các phân hệ được trao đổi thuần túy thông qua REST API do Integration Service điều phối.
- Tuyệt đối không dùng query chéo giữa các database.

### BR-002: Chuẩn hóa Tiền tệ và Thời gian
- Tất cả các trường tiền tệ (`price`, `unit_price`, `subtotal`, `total_amount`, `amount`) lưu trữ dưới dạng số nguyên `INTEGER`, đơn vị tính là **VNĐ**. Không sử dụng số thực `FLOAT` để tránh sai số dấu phẩy động.
- Tất cả các trường thời gian lưu trữ chuỗi ISO 8601 theo giờ quốc tế **UTC** (ví dụ: `2026-11-30T10:00:00+00:00`).

### BR-003: Chống xử lý lặp (Idempotency)
- **Tạo đơn hàng:** API nhận header `Idempotency-Key` từ Frontend để tránh người dùng nhấn đúp tạo đơn trùng.
- **Biến động kho:** Mọi thao tác nhập/xuất/hoàn kho bắt buộc phải có `operation_id` duy nhất. Nếu gửi lại cùng `operation_id`, hệ thống trả về kết quả trước đó mà không trừ/cộng kho lần thứ hai.
- **Thanh toán:** Mỗi giao dịch thanh toán bắt buộc có `transaction_code` duy nhất.

---

## 2. Quy tắc Nghiệp vụ Bán hàng (Sales)

### BR-S01: Tạo đơn hàng
- Đơn hàng phải có ít nhất 1 mặt hàng (`items` không được rỗng).
- Số lượng mua của từng mặt hàng phải lớn hơn 0 (`quantity >= 1`).
- Khách hàng phải tồn tại và đang hoạt động (`is_active = 1`).
- Frontend không được gửi `unit_price` hoặc `total_amount`. Backend có trách nhiệm tra cứu giá bán từ Inventory Service thời điểm tạo đơn.

### BR-S02: Chụp giá sản phẩm thời điểm đặt (Price Snapshot)
- Đơn giá (`unit_price`) và tên sản phẩm (`product_name`) được ghi lại vào dòng đơn hàng tại thời điểm đặt để bảo đảm tính toàn vẹn lịch sử kể cả khi sản phẩm trên kho thay đổi giá sau đó.
- `subtotal = quantity * unit_price` và `total_amount = sum(subtotal)`.

### BR-S03: Vòng đời trạng thái đơn hàng
- Đơn hàng khởi tạo với trạng thái `PENDING`.
- Chỉ chuyển sang `CONFIRMED` khi: Kiểm tra kho đủ hàng -> Xuất kho thành công -> Lập hóa đơn thành công.
- Nếu kho không đủ hàng -> Đơn hàng bị chuyển thành `REJECTED`.
- Đơn hàng chỉ chuyển sang `COMPLETED` sau khi hóa đơn được thanh toán `PAID`.
- Không cho phép xóa cứng khách hàng nếu đã có đơn hàng tham chiếu (`ON DELETE RESTRICT`).

---

## 3. Quy tắc Nghiệp vụ Kho hàng (Inventory)

### BR-I01: Bảo toàn Tồn kho không âm
- `stock_quantity >= 0` được ràng buộc chặt chẽ bằng CHECK constraint tại database.
- Không cho phép cập nhật trực tiếp `stock_quantity` qua API sửa thông tin sản phẩm.
- Tồn kho chỉ được biến động thông qua các nghiệp vụ xuất/nhập kho có ghi nhật ký (`stock_movements`).

### BR-I02: Bồi hoàn Tồn kho (Saga Compensation)
- Khi quy trình tạo đơn hàng gặp sự cố ở bước lập hóa đơn sau khi đã xuất kho, Integration Service kích hoạt lệnh gọi `POST /internal/stock/restore` để hoàn trả lại số lượng đã xuất kho.

---

## 4. Quy tắc Nghiệp vụ Hóa đơn (Invoice)

### BR-V01: Lập hóa đơn
- Hóa đơn chỉ được tạo từ đơn hàng đã được xác nhận.
- Mỗi đơn hàng chỉ có **tối đa một hóa đơn** (`order_id UNIQUE`).
- Trạng thái ban đầu: `payment_status = 'UNPAID'` và `invoice_status = 'ACTIVE'`.

### BR-V02: Trạng thái thanh toán hóa đơn
- Hóa đơn chỉ được chuyển sang `PAID` khi có thông báo thanh toán thành công từ Payment Service.
- Hóa đơn có `payment_status = 'PAID'` bắt buộc phải có thời điểm ghi nhận `paid_at`.
- Hóa đơn đã bị hủy (`CANCELLED`) không được phép chuyển sang `PAID`.

---

## 5. Quy tắc Nghiệp vụ Thanh toán (Payment)

### BR-P01: Khớp số tiền thanh toán
- Số tiền thanh toán (`amount`) phải bằng đúng tổng tiền của hóa đơn (`total_amount`). Hệ thống hiện tại không hỗ trợ thanh toán từng phần hoặc thanh toán vượt mức.
- Số tiền thanh toán phải lớn hơn 0 VNĐ (`amount > 0`).

### BR-P02: Duy nhất một giao dịch thành công cho mỗi hóa đơn
- Được bảo đảm bằng **Unique Partial Index**: Mỗi hóa đơn chỉ được phép có tối đa một giao dịch mang trạng thái `SUCCESS`.
- Giao dịch `SUCCESS` bắt buộc phải có thời điểm xác nhận tiền về `confirmed_at`.
- Sau khi Payment Service ghi nhận `SUCCESS`, hệ thống gọi API của Invoice Service để chuyển trạng thái hóa đơn sang `PAID`.
