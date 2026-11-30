"""
start.py – Script khởi động toàn bộ hệ thống MiniERP bằng một lệnh.

Cách sử dụng:
    python start.py

Các dịch vụ được khởi động:
    - Integration Service  : http://127.0.0.1:8000
    - Sales Service        : http://127.0.0.1:8001
    - Inventory Service    : http://127.0.0.1:8002
    - Invoice Service      : http://127.0.0.1:8003
    - Payment Service      : http://127.0.0.1:8004
    - Frontend (HTTP)      : http://127.0.0.1:3000

Yêu cầu:
    - Python >= 3.11
    - Đã cài thư viện từ backend/requirements.txt
    - File .env đã được tạo từ .env.example (nếu cần tùy chỉnh cổng)

Dừng hệ thống:
    Nhấn Ctrl+C
"""

import os
import sys
import time
import signal
import socket
import subprocess
from pathlib import Path

# ---------------------------------------------------------------------------
# Đường dẫn gốc dự án
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent

# ---------------------------------------------------------------------------
# Cấu hình dịch vụ
# ---------------------------------------------------------------------------
SERVICES = [
    {
        "name": "Integration Service",
        "module": "backend.integration_service.main:app",
        "port": int(os.getenv("INTEGRATION_PORT", "8000")),
        "url": "http://127.0.0.1:{port}",
    },
    {
        "name": "Sales Service",
        "module": "backend.sales_service.main:app",
        "port": int(os.getenv("SALES_PORT", "8001")),
        "url": "http://127.0.0.1:{port}",
    },
    {
        "name": "Inventory Service",
        "module": "backend.inventory_service.main:app",
        "port": int(os.getenv("INVENTORY_PORT", "8002")),
        "url": "http://127.0.0.1:{port}",
    },
    {
        "name": "Invoice Service",
        "module": "backend.invoice_service.main:app",
        "port": int(os.getenv("INVOICE_PORT", "8003")),
        "url": "http://127.0.0.1:{port}",
    },
    {
        "name": "Payment Service",
        "module": "backend.payment_service.main:app",
        "port": int(os.getenv("PAYMENT_PORT", "8004")),
        "url": "http://127.0.0.1:{port}",
    },
]

FRONTEND_PORT = int(os.getenv("FRONTEND_PORT", "3000"))
FRONTEND_DIR = PROJECT_ROOT / "frontend"

# Danh sách tiến trình do script tạo ra
_processes: list[subprocess.Popen] = []


# ---------------------------------------------------------------------------
# Hàm tiện ích
# ---------------------------------------------------------------------------

def print_banner():
    """In tiêu đề khởi động."""
    print("=" * 60)
    print("  MiniERP – Hệ thống ERP thu nhỏ")
    print("  Nhóm 7 – PTIT – Nhập môn Tích hợp Hệ thống")
    print("=" * 60)
    print()


def is_port_in_use(port: int) -> bool:
    """Kiểm tra xem cổng có đang được sử dụng không."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1)
        return s.connect_ex(("127.0.0.1", port)) == 0


def check_ports() -> bool:
    """
    Kiểm tra tất cả cổng trước khi khởi động.

    Returns:
        True nếu tất cả cổng đều trống; False nếu có cổng đang bị chiếm.
    """
    all_ports = [svc["port"] for svc in SERVICES] + [FRONTEND_PORT]
    occupied = []
    for port in all_ports:
        if is_port_in_use(port):
            occupied.append(port)

    if occupied:
        print(f"[LỖI] Các cổng sau đang bị chiếm dụng: {occupied}")
        print("       Vui lòng tắt tiến trình đang dùng cổng đó trước khi chạy lại.")
        return False
    return True


def load_dotenv_if_exists():
    """Nạp file .env nếu tồn tại (không bắt buộc phải có python-dotenv)."""
    env_file = PROJECT_ROOT / ".env"
    if not env_file.exists():
        env_example = PROJECT_ROOT / ".env.example"
        print(f"[INFO] Không tìm thấy .env – sử dụng giá trị mặc định.")
        print(f"       Tạo .env từ: cp {env_example.name} .env")
        return

    # Đọc thủ công để không phụ thuộc python-dotenv ở tầng script này
    with open(env_file, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, value = line.partition("=")
                os.environ.setdefault(key.strip(), value.strip())
    print(f"[INFO] Đã nạp cấu hình từ .env")


def start_fastapi_service(service: dict) -> subprocess.Popen:
    """
    Khởi động một dịch vụ FastAPI bằng uvicorn.

    Args:
        service: Dict chứa name, module, port.

    Returns:
        subprocess.Popen của tiến trình đã khởi động.
    """
    port = service["port"]
    name = service["name"]
    module = service["module"]

    cmd = [
        sys.executable, "-m", "uvicorn",
        module,
        "--host", "127.0.0.1",
        "--port", str(port),
    ]

    proc = subprocess.Popen(
        cmd,
        cwd=str(PROJECT_ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    print(f"  ✓ {name} đang khởi động (PID {proc.pid}) → http://127.0.0.1:{port}")
    return proc


def start_frontend_server() -> subprocess.Popen:
    """
    Khởi động HTTP server đơn giản cho Frontend bằng http.server của Python.

    Returns:
        subprocess.Popen của tiến trình đã khởi động.
    """
    cmd = [
        sys.executable, "-m", "http.server",
        str(FRONTEND_PORT),
        "--directory", str(FRONTEND_DIR),
        "--bind", "127.0.0.1",
    ]
    proc = subprocess.Popen(
        cmd,
        cwd=str(PROJECT_ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    print(f"  ✓ Frontend đang khởi động (PID {proc.pid}) → http://127.0.0.1:{FRONTEND_PORT}")
    return proc


def wait_for_service(port: int, timeout: int = 15) -> bool:
    """
    Chờ dịch vụ sẵn sàng lắng nghe trên cổng.

    Args:
        port: Cổng cần kiểm tra.
        timeout: Thời gian chờ tối đa (giây).

    Returns:
        True nếu dịch vụ sẵn sàng; False nếu hết thời gian.
    """
    deadline = time.time() + timeout
    while time.time() < deadline:
        if is_port_in_use(port):
            return True
        time.sleep(0.5)
    return False


def check_health(port: int) -> bool:
    """
    Kiểm tra endpoint /health của dịch vụ bằng socket HTTP thủ công.

    Args:
        port: Cổng của dịch vụ cần kiểm tra.

    Returns:
        True nếu nhận được HTTP 200; False nếu có lỗi.
    """
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(3)
            s.connect(("127.0.0.1", port))
            request = (
                f"GET /health HTTP/1.1\r\n"
                f"Host: 127.0.0.1:{port}\r\n"
                f"Connection: close\r\n\r\n"
            )
            s.sendall(request.encode())
            response = s.recv(256).decode(errors="ignore")
            return "200" in response.split("\r\n")[0]
    except Exception:
        return False


def stop_all():
    """Dừng tất cả tiến trình do script tạo ra."""
    print("\n[INFO] Đang dừng tất cả dịch vụ...")
    for proc in _processes:
        try:
            proc.terminate()
        except Exception:
            pass
    # Chờ tối đa 5 giây
    for proc in _processes:
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
    print("[INFO] Tất cả dịch vụ đã dừng.")


def handle_signal(sig, frame):
    """Xử lý tín hiệu Ctrl+C (SIGINT) hoặc SIGTERM."""
    stop_all()
    sys.exit(0)


# ---------------------------------------------------------------------------
# Hàm chính
# ---------------------------------------------------------------------------

def main():
    print_banner()

    # Nạp .env
    load_dotenv_if_exists()

    # Kiểm tra cổng
    print("\n[Bước 1] Kiểm tra cổng dịch vụ...")
    if not check_ports():
        sys.exit(1)
    print("  ✓ Tất cả cổng đều trống.\n")

    # Đăng ký xử lý tín hiệu dừng
    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    # Khởi động các dịch vụ FastAPI
    print("[Bước 2] Khởi động các dịch vụ Backend...")
    for svc in SERVICES:
        proc = start_fastapi_service(svc)
        _processes.append(proc)

    # Khởi động Frontend
    print("\n[Bước 3] Khởi động Frontend...")
    fe_proc = start_frontend_server()
    _processes.append(fe_proc)

    # Chờ dịch vụ sẵn sàng
    print("\n[Bước 4] Chờ các dịch vụ sẵn sàng...")
    all_ok = True
    for svc in SERVICES:
        port = svc["port"]
        name = svc["name"]
        if wait_for_service(port, timeout=20):
            ok = check_health(port)
            status = "✓ OK" if ok else "⚠ Khởi động nhưng /health không phản hồi"
            print(f"  {status} – {name} (:{port})")
            if not ok:
                all_ok = False
        else:
            print(f"  ✗ THẤT BẠI – {name} (:{port}) không phản hồi sau 20 giây")
            all_ok = False

    # Kiểm tra Frontend
    if wait_for_service(FRONTEND_PORT, timeout=10):
        print(f"  ✓ OK – Frontend (:{FRONTEND_PORT})")
    else:
        print(f"  ✗ THẤT BẠI – Frontend (:{FRONTEND_PORT})")
        all_ok = False

    # Hiển thị địa chỉ truy cập
    print()
    print("=" * 60)
    if all_ok:
        print("  ✅ Hệ thống MiniERP đã khởi động thành công!")
    else:
        print("  ⚠️  Hệ thống khởi động với một số cảnh báo (xem bên trên).")
    print("=" * 60)
    print()
    print("  Địa chỉ truy cập:")
    print(f"  • Frontend          : http://127.0.0.1:{FRONTEND_PORT}")
    print(f"  • Integration API   : http://127.0.0.1:8000  (Swagger: /docs)")
    print(f"  • Sales API         : http://127.0.0.1:8001  (Swagger: /docs)")
    print(f"  • Inventory API     : http://127.0.0.1:8002  (Swagger: /docs)")
    print(f"  • Invoice API       : http://127.0.0.1:8003  (Swagger: /docs)")
    print(f"  • Payment API       : http://127.0.0.1:8004  (Swagger: /docs)")
    print()
    print("  Nhấn Ctrl+C để dừng toàn bộ hệ thống.")
    print("=" * 60)

    # Giữ script chạy và in log từ các tiến trình con nếu cần
    try:
        while True:
            # Kiểm tra tiến trình còn sống
            for proc in _processes:
                ret = proc.poll()
                if ret is not None:
                    # Tiến trình đã dừng bất thường
                    print(f"\n[CẢNH BÁO] Một tiến trình (PID {proc.pid}) đã dừng (exit={ret}).")
            time.sleep(5)
    except KeyboardInterrupt:
        pass
    finally:
        stop_all()


if __name__ == "__main__":
    main()
