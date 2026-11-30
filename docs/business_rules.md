# Quy tắc Nghiệp vụ – MiniERP

> **Trạng thái:** Khởi tạo – Sẽ được bổ sung chi tiết khi triển khai nghiệp vụ.

## 1. Quy tắc chung

### BR-001: Phân quyền dữ liệu

- Mỗi phân hệ chỉ được đọc/ghi database của chính nó.
- Dữ liệu từ phân hệ khác phải được lấy qua REST API.

### BR-002: Tính nhất quán dữ liệu

- Giá sản phẩm tại thời điểm đặt hàng phải được lưu vào `order_items.unit_price` (snapshot).
- Không được tính lại giá từ Inventory sau khi đơn hàng đã được tạo.

### BR-003: Mã sản phẩm (SKU)

- SKU phải là duy nhất trong toàn hệ thống.
- SKU không được thay đổi sau khi sản phẩm đã có giao dịch.

## 2. Quy tắc nghiệp vụ Sales

### BR-S01: Tạo đơn hàng

- Đơn hàng phải có ít nhất một sản phẩm.
- Số lượng mỗi sản phẩm phải lớn hơn 0.
- Khách hàng phải tồn tại trước khi tạo đơn hàng.

### BR-S02: Trạng thái đơn hàng

- Đơn hàng mới được tạo với `status = pending`.
- Chỉ được chuyển: `pending → confirmed`, `pending → cancelled`, `confirmed → completed`.
- Đơn hàng đã `cancelled` hoặc `completed` không được thay đổi trạng thái.

## 3. Quy tắc nghiệp vụ Inventory

### BR-I01: Tồn kho không âm

- Số lượng tồn kho (`stock_qty`) không được nhỏ hơn 0.
- Mọi yêu cầu xuất kho phải kiểm tra tồn kho trước khi thực hiện.

### BR-I02: Ghi nhật ký kho

- Mọi thay đổi tồn kho (nhập/xuất/điều chỉnh) phải tạo bản ghi `stock_movement`.
- Bản ghi `stock_movement` không được xóa.

## 4. Quy tắc nghiệp vụ Invoice

### BR-V01: Tạo hóa đơn

- Hóa đơn chỉ được tạo sau khi đơn hàng có `status = confirmed`.
- Mỗi đơn hàng chỉ được có một hóa đơn hoạt động (chưa `cancelled`).

### BR-V02: Trạng thái hóa đơn

- Hóa đơn mới luôn có `status = unpaid`.
- Chuyển sang `paid` chỉ khi Payment Service xác nhận thanh toán thành công.

## 5. Quy tắc nghiệp vụ Payment

### BR-P01: Số tiền thanh toán

- Số tiền thanh toán phải bằng hoặc lớn hơn tổng giá trị hóa đơn.
- (Giai đoạn v0.1: chấp nhận thanh toán đúng số tiền hóa đơn)

### BR-P02: Thông báo sau thanh toán

- Sau khi lưu thanh toán thành công, Payment Service phải thông báo cho Invoice Service.
- Nếu thông báo thất bại, cần ghi log lỗi nhưng không rollback bản ghi thanh toán.
  (Sẽ bổ sung cơ chế retry ở phiên bản sau)

## 6. Ghi chú bổ sung

> Các quy tắc này sẽ được cụ thể hóa trong quá trình triển khai nghiệp vụ.
> Nếu có xung đột giữa tài liệu và code, **code là nguồn chính xác**.
