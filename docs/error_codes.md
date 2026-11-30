# Danh mục Mã Lỗi Chuẩn hóa (Error Codes) – MiniERP

> Toàn bộ hệ thống MiniERP sử dụng danh sách mã lỗi chuẩn thống nhất dưới đây.  
> Frontend và Tester dựa vào `HTTP Status` và `error.code` để thực hiện hành vi tương ứng.

---

| Mã lỗi (`error.code`) | HTTP Status | Phân hệ phát sinh | Thông báo tiếng Việt mẫu | Hành vi Frontend dự kiến | Cho phép thử lại? |
|---|:---:|---|---|---|:---:|
| `VALIDATION_ERROR` | 422 | Tất cả | Dữ liệu gửi lên không đúng định dạng hoặc thiếu trường bắt buộc | Hiển thị thông báo lỗi dưới từng ô nhập liệu của form | Có (sau khi sửa form) |
| `CUSTOMER_NOT_FOUND` | 404 | Sales | Không tìm thấy thông tin khách hàng trong hệ thống | Báo lỗi không tìm thấy, gợi ý tạo mới khách hàng | Không |
| `CUSTOMER_INACTIVE` | 400 | Sales | Khách hàng đã bị khóa hoạt động | Báo khách hàng ngưng hoạt động, vô hiệu nút đặt hàng | Không |
| `PRODUCT_NOT_FOUND` | 404 | Inventory | Sản phẩm không tồn tại trong danh mục | Xóa sản phẩm khỏi giỏ hàng hoặc thông báo hết bán | Không |
| `PRODUCT_INACTIVE` | 400 | Inventory | Sản phẩm đã ngừng kinh doanh | Đánh dấu mờ sản phẩm, không cho chọn | Không |
| `INVALID_QUANTITY` | 400 | Sales / Kho | Số lượng đặt mua hoặc biến động kho không hợp lệ | Yêu cầu nhập số lượng nguyên dương (>= 1) | Có |
| `INSUFFICIENT_STOCK` | 400 | Inventory / Hub | Số lượng sản phẩm trong kho không đủ đáp ứng yêu cầu đặt hàng | Hiển thị popup thông báo số lượng tồn khả dụng hiện có | Có (giảm số lượng) |
| `ORDER_NOT_FOUND` | 404 | Sales / Hub | Không tìm thấy đơn hàng | Hiển thị thông báo không tìm thấy đơn hàng | Không |
| `INVALID_ORDER_STATUS` | 409 | Sales | Trạng thái đơn hàng không hợp lệ để thực hiện thao tác này | Làm mới lại trang để lấy trạng thái mới nhất | Không |
| `INVOICE_NOT_FOUND` | 404 | Invoice | Không tìm thấy hóa đơn cần tra cứu hoặc thanh toán | Báo lỗi không tồn tại hóa đơn | Không |
| `INVOICE_ALREADY_PAID` | 409 | Invoice / Hub | Hóa đơn này đã được thanh toán hoàn tất trước đó | Vô hiệu hóa nút thanh toán, đổi badge thành "Đã thanh toán" | Không |
| `INVOICE_CANCELLED` | 409 | Invoice | Hóa đơn đã bị hủy, không thể thực hiện thanh toán | Báo lỗi hóa đơn đã hủy | Không |
| `PAYMENT_AMOUNT_MISMATCH`| 400 | Payment / Hub | Số tiền thanh toán không khớp với tổng tiền trên hóa đơn | Báo lỗi số tiền sai lệch, gợi ý nhập đúng số tiền | Có |
| `DUPLICATE_TRANSACTION` | 409 | Payment | Mã giao dịch thanh toán đã tồn tại trong hệ thống | Yêu cầu kiểm tra lại mã biên lai hoặc tra cứu giao dịch cũ | Có (đổi mã) |
| `IDEMPOTENCY_CONFLICT` | 409 | Tất cả | Yêu cầu bị trùng lặp khóa định danh nhưng nội dung khác nhau | Thông báo xung đột thao tác, yêu cầu tải lại trang | Không |
| `SERVICE_UNAVAILABLE` | 503 | Integration | Dịch vụ nội bộ hiện không khả dụng, vui lòng thử lại sau | Hiển thị banner cảnh báo hệ thống bận, gợi ý thử lại sau 30s | Có (sau 30s) |
| `SERVICE_TIMEOUT` | 504 | Integration | Dịch vụ nội bộ phản hồi quá thời gian quy định | Thông báo giao dịch đang xử lý, cung cấp mã tra cứu | Có (tra cứu trạng thái) |
| `WORKFLOW_IN_PROGRESS` | 409 | Integration | Quy trình xử lý đơn hàng/thanh toán đang chạy | Hiển thị màn hình loading chờ hoàn tất | Có (polling) |
| `WORKFLOW_FAILED` | 500 | Integration | Quy trình tích hợp liên phân hệ gặp sự cố và đã bồi hoàn | Báo lỗi giao dịch thất bại, thông báo lý do chi tiết | Có |
| `INTERNAL_ERROR` | 500 | Tất cả | Đã xảy ra lỗi nội bộ máy chủ | Báo người dùng liên hệ quản trị viên | Có |
| `DUPLICATE_SKU` | 409 | Inventory | Mã SKU sản phẩm đã tồn tại trong hệ thống | Báo lỗi trùng SKU, yêu cầu nhập mã SKU khác | Có (sửa SKU) |
| `OPERATION_NOT_FOUND` | 404 | Inventory | Không tìm thấy thao tác kho theo mã operation_id | Xác nhận thao tác chưa từng được thực hiện | Không |
| `INVALID_RESTORE_REQUEST` | 400 | Inventory | Yêu cầu hoàn kho không hợp lệ hoặc vượt quá số đã xuất | Kiểm tra lại đơn hàng và số lượng đã xuất thực tế | Không |
| `PAYMENT_NOT_FOUND` | 404 | Payment | Không tìm thấy giao dịch thanh toán | Kiểm tra lại mã thanh toán hoặc mã giao dịch | Không |
