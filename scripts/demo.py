"""建立執行環境並啟動本機展示。"""
import os
import signal
import socket
import subprocess
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def port_available():
    with socket.socket() as probe:
        if os.name == "nt":
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            probe.bind(("127.0.0.1", 8765))
        except OSError:
            return False
    return True


def run_server(python):
    windows = os.name == "nt"
    child = subprocess.Popen(
        [python, "-m", "uvicorn", "aoi.web:app", "--host", "127.0.0.1", "--port", "8765", "--no-use-colors"],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        encoding="utf-8", errors="replace",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if windows else 0,
    )
    stop = threading.Event()

    def watch_enter():
        # 直接讀取描述符，讓背景等待不占用 Python 的 stdin 緩衝鎖。
        try:
            if os.read(sys.stdin.fileno(), 1):
                stop.set()
        except (OSError, ValueError):
            pass

    def relay_log():
        # Uvicorn 在完成應用暖機且成功監聽後才輸出這一行。
        for line in child.stdout:
            print(line, end="", flush=True)
            if "Uvicorn running on http://127.0.0.1:8765" in line:
                print("開啟 http://127.0.0.1:8765　按 Enter 或 Ctrl+C 結束。", flush=True)

    logger = threading.Thread(target=relay_log)
    logger.start()
    threading.Thread(target=watch_enter, daemon=True).start()
    try:
        while child.poll() is None:
            if stop.wait(0.2):
                break
        if child.poll() is not None:
            return child.returncode
    except KeyboardInterrupt:
        pass
    finally:
        if child.poll() is None:
            try:
                child.send_signal(signal.CTRL_BREAK_EVENT if windows else signal.SIGTERM)
                child.wait(timeout=4)
            except (OSError, subprocess.TimeoutExpired):
                child.terminate()
                child.wait()
        logger.join()
    return 0


def main():
    os.chdir(ROOT)
    if not port_available():
        print("無法啟動：本機埠 8765 已被其他程式佔用或無法使用，請釋放後重試。", flush=True)
        return 1
    python = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.exists():
        subprocess.run([sys.executable, "-m", "venv", ".venv"], check=True)
    subprocess.run([python, "-m", "pip", "install", "--disable-pip-version-check",
                    "-r", "requirements.txt"], check=True)
    subprocess.run([python, "-m", "aoi.generate", "--root", "data/demo"], check=True)
    return run_server(python)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        pass
