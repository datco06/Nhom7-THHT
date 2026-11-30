# Sơ đồ và Ma trận Chuyển Trạng thái Nghiệp vụ – MiniERP

> Tài liệu chuẩn hóa vòng đời trạng thái của các thực thể cốt lõi trong hệ thống:  
> Đơn hàng (Orders), Hóa đơn (Invoices), Giao dịch thanh toán (Payments) và Tiến trình tích hợp (Saga Workflows).

---

## 1. Vòng đời Trạng thái Đơn hàng (Order State Machine)

### 1.1. Sơ đồ trạng thái Mermaid
```mermaid
stateDiagram-v2
    [*] --> PENDING: Khách gửi đơn hàng
    PENDING --> PROCESSING: Bắt đầu kiểm tra kho
    PROCESSING --> CONFIRMED: Đủ hàng & Đã xuất kho & Đã tạo hóa đơn
    PROCESSING --> REJECTED: Hết hàng trong kho (INSUFFICIENT_STOCK)
    PROCESSING --> FAILED: Lỗi dịch vụ trong quá trình tạo
    PENDING --> CANCELLED: Khách hủy đơn khi chưa xử lý
    CONFIRMED --> COMPLETED: Đã thanh toán & Giao hàng thành công
    CONFIRMED --> CANCELLED: Khách hủy đơn (kích hoạt hoàn kho Saga)

    COMPLETED --> [*]
    CANCELLED --> [*]
    REJECTED --> [*]
    FAILED --> [*]
```

### 1.2. Ma trận chuyển trạng thái Đơn hàng
| Trạng thái hiện tại | Trạng thái kế tiếp hợp lệ | Điều kiện chuyển trạng thái | Phân hệ có quyền cập nhật |
|---|---|---|---|
| `PENDING` | `PROCESSING`, `CANCELLED` | Bắt đầu xử lý tích hợp hoặc khách hủy đơn | Sales / Integration |
| `PROCESSING` | `CONFIRMED` | Đủ kho, xuất kho thành công, tạo hóa đơn thành công | Integration Service |
| `PROCESSING` | `REJECTED` | Kho không đủ số lượng tồn | Integration Service |
| `PROCESSING` | `FAILED` | Lỗi mạng hoặc sự cố hệ thống khi điều phối | Integration Service |
| `CONFIRMED` | `COMPLETED` | Hóa đơn được thanh toán thành công | Integration Service |
| `CONFIRMED` | `CANCELLED` | Yêu cầu hủy đơn hợp lệ (bồi hoàn kho) | Integration Service |
| `COMPLETED` | *(Không có)* | Trạng thái kết thúc | Không |
| `CANCELLED` | *(Không có)* | Trạng thái kết thúc | Không |
| `REJECTED` | *(Không có)* | Trạng thái kết thúc | Không |
| `FAILED` | *(Không có)* | Trạng thái kết thúc | Không |

---

## 2. Vòng đời Trạng thái Hóa đơn (Invoice State Machine)

### 2.1. Sơ đồ trạng thái
```mermaid
stateDiagram-v2
    [*] --> UNPAID: Tạo từ đơn hàng CONFIRMED
    UNPAID --> PAID: Payment Service xác nhận SUCCESS
    UNPAID --> CANCELLED: Đơn hàng bị hủy

    PAID --> [*]
    CANCELLED --> [*]
```

### 2.2. Ma trận chuyển trạng thái Hóa đơn
| Trạng thái hiện tại | Trạng thái kế tiếp | Điều kiện chuyển | Ràng buộc bảo đảm |
|---|---|---|---|
| `UNPAID` (ACTIVE) | `PAID` (ACTIVE) | Giao dịch thanh toán ghi nhận `SUCCESS` | Bắt buộc cập nhật kèm `paid_at` |
| `UNPAID` (ACTIVE) | `CANCELLED` | Đơn hàng bị hủy trước khi thanh toán | Không cho phép chuyển `CANCELLED` sang `PAID` |
| `PAID` | *(Không có)* | Hóa đơn đã thanh toán xong | Không thể hủy hoặc chuyển về UNPAID |

---

## 3. Vòng đời Giao dịch Thanh toán (Payment State Machine)

### 3.1. Sơ đồ trạng thái
```mermaid
stateDiagram-v2
    [*] --> PENDING: Tiếp nhận yêu cầu thanh toán
    PENDING --> SUCCESS: Xác nhận số tiền và biên lai hợp lệ
    PENDING --> FAILED: Sai số tiền / Lỗi ngân hàng giả lập

    SUCCESS --> [*]
    FAILED --> [*]
```

### 3.2. Ma trận chuyển trạng thái Thanh toán
| Trạng thái hiện tại | Trạng thái kế tiếp | Điều kiện chuyển | Ràng buộc bảo đảm |
|---|---|---|---|
| `PENDING` | `SUCCESS` | Đúng số tiền hóa đơn, `transaction_code` duy nhất | Bắt buộc có `confirmed_at`. Tối đa 1 SUCCESS / hóa đơn |
| `PENDING` | `FAILED` | Sai số tiền hoặc hủy giao dịch | Ghi nhận `failure_reason` |

---

## 4. Vòng đời Saga Workflow (Integration Service)

### 4.1. Sơ đồ trạng thái
```mermaid
stateDiagram-v2
    [*] --> PENDING: Tiếp nhận yêu cầu workflow
    PENDING --> RUNNING: Bắt đầu thực thi các bước
    RUNNING --> COMPLETED: Mọi bước hoàn thành thành công
    RUNNING --> COMPENSATING: Một bước bị lỗi, kích hoạt bồi hoàn
    COMPENSATING --> COMPENSATED: Đã hoàn kho và cập nhật đơn hàng xong
    COMPENSATING --> FAILED: Bồi hoàn thất bại cần can thiệp

    COMPLETED --> [*]
    COMPENSATED --> [*]
    FAILED --> [*]
```
