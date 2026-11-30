# Phân công Thành viên – Nhóm 7

## Thông tin nhóm

- **Tên nhóm:** Nhóm 7
- **Môn học:** Nhập môn Tích hợp Hệ thống
- **Trường:** Học viện Công nghệ Bưu chính Viễn thông (PTIT)
- **Chủ đề:** 08 – Tích hợp các phân hệ nghiệp vụ trong hệ thống ERP thu nhỏ

---

## Thành viên 1 – Nhóm trưởng

**Vai trò:** Backend & System Integration Developer

**Phạm vi công việc:**
- Thiết kế và xây dựng toàn bộ Backend (5 dịch vụ FastAPI).
- Thiết kế cơ sở dữ liệu SQLite cho từng phân hệ.
- Xây dựng Integration Service (Hub & Spoke).
- Thiết kế và triển khai API (routes, schemas, services).
- Điều phối workflow nghiệp vụ (workflow.py).
- Viết tài liệu kiến trúc và API contract.
- Quản lý Git: merge pull request, quản lý nhánh.
- Hướng dẫn Thành viên 2 về API contract.
- Hỗ trợ Thành viên 3 về môi trường kiểm thử.

**Phạm vi không được làm:**
- Không thiết kế giao diện Frontend (trừ bộ khung khởi tạo).

**Nhánh Git:** `feature/backend` → merge vào `main`

---

## Thành viên 2 – Frontend Developer

**Vai trò:** Frontend Developer

**Phạm vi công việc:**
- Thiết kế và xây dựng toàn bộ giao diện người dùng (HTML5, CSS3, JavaScript).
- Kết nối giao diện với Integration Service qua REST API.
- Xây dựng các trang: Dashboard, Sales, Inventory, Invoices, Payments, Integration Logs.
- Xử lý hiển thị dữ liệu và phản hồi lỗi từ API.

**Phạm vi không được làm:**
- Không chỉnh sửa code Backend.
- Không truy cập trực tiếp database.
- Không gọi trực tiếp Sales/Inventory/Invoice/Payment Service (chỉ gọi Integration Service).

**Nhánh Git:** `feature/frontend` → merge vào `main`

---

## Thành viên 3 – Tester

**Vai trò:** Tester

**Phạm vi công việc:**
- Kiểm thử API bằng Postman (tạo collection, thiết lập test cases).
- Kiểm thử tích hợp toàn bộ workflow sau khi Backend và Frontend hoàn thành.
- Viết báo cáo kiểm thử (testing report).
- Thu thập bằng chứng kiểm thử (screenshot, Postman test results).
- Viết test script bằng Pytest (nếu có).

**Phạm vi không được làm:**
- Không chỉnh sửa mã nguồn Backend hoặc Frontend trong quá trình kiểm thử.

**Nhánh Git:** Kiểm thử trên nhánh `main` sau khi tích hợp.

---

## Trách nhiệm chung

| Trách nhiệm | TV1 | TV2 | TV3 |
|---|:---:|:---:|:---:|
| Backend (FastAPI) | ✅ | ❌ | ❌ |
| Database design | ✅ | ❌ | ❌ |
| Integration Service | ✅ | ❌ | ❌ |
| Frontend (HTML/JS) | 🔲 Khung | ✅ | ❌ |
| API Contract | ✅ | 📖 Đọc | ❌ |
| Unit Test (Pytest) | ✅ | ❌ | ✅ |
| API Test (Postman) | ❌ | ❌ | ✅ |
| Báo cáo kiểm thử | ❌ | ❌ | ✅ |
| Tài liệu kiến trúc | ✅ | ❌ | ❌ |
| Quản lý Git | ✅ | ❌ | ❌ |

> ✅ = Chịu trách nhiệm chính | 📖 = Tham chiếu | 🔲 = Hỗ trợ khởi tạo
