# Tests – MiniERP

## Giới thiệu

Thư mục chứa toàn bộ bài kiểm thử của hệ thống MiniERP.

**Phụ trách:** Thành viên 3 (Tester) phối hợp với Thành viên 1 (Backend).

## Cấu trúc

```
tests/
├── unit/           # Kiểm thử đơn vị – test từng hàm trong services.py
├── integration/    # Kiểm thử tích hợp – test workflow giữa các phân hệ
└── end_to_end/     # Kiểm thử E2E – test từ Frontend đến database
```

## Chạy kiểm thử

```bash
# Cài đặt thư viện kiểm thử
pip install -r backend/requirements.txt

# Chạy toàn bộ
pytest tests/ -v

# Chạy từng nhóm
pytest tests/unit/ -v
pytest tests/integration/ -v
```

## Trạng thái

🟡 **Khởi tạo** – Chưa có bài kiểm thử nghiệp vụ. Sẽ bổ sung sau khi Backend hoàn thành.
