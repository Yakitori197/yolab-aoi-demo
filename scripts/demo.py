"""建立執行環境並啟動本機展示。"""
import os
import signal
import subprocess
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_server(python):
    windows = os.name == "nt"
    child = subprocess.Popen(
        [python, "-m", "uvicorn", "aoi.web:app", "--host", "127.0.0.1", "--port", "8765"],
        stdin=subprocess.DEVNULL,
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

    threading.Thread(target=watch_enter, daemon=True).start()
    print("開啟 http://127.0.0.1:8765　按 Enter 或 Ctrl+C 結束。", flush=True)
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
    return 0


def main():
    os.chdir(ROOT)
    python = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.exists():
        subprocess.run([sys.executable, "-m", "venv", ".venv"], check=True)
    subprocess.run([python, "-m", "pip", "install", "--disable-pip-version-check",
                    "-r", "requirements.txt"], check=True)
    subprocess.run([python, "-m", "aoi.generate", "--root", "data/demo"], check=True)
    return run_server(python)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        pass
