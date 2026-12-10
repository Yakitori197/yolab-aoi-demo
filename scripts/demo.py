"""從乾淨 clone 啟動本機展示。"""
import os
import subprocess
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORT = 8765


def serve():
    import uvicorn

    server = uvicorn.Server(uvicorn.Config("aoi.web:app", host="127.0.0.1", port=PORT))

    def stop_on_enter():
        try:
            input()
        except EOFError:
            return
        server.should_exit = True

    threading.Thread(target=stop_on_enter, daemon=True).start()
    server.run()


def main():
    os.chdir(ROOT)
    if "--serve" in sys.argv:
        sys.path.insert(0, str(ROOT))
        serve()
        return
    python = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.exists():
        subprocess.run([sys.executable, "-m", "venv", ".venv"], check=True)
    subprocess.run([python, "-m", "pip", "install", "--disable-pip-version-check",
                    "-r", "requirements.txt"], check=True)
    subprocess.run([python, "-m", "aoi.generate", "--root", "data/demo"], check=True)
    print(f"開啟 http://127.0.0.1:{PORT}　按 Enter 或 Ctrl+C 結束。", flush=True)
    child = subprocess.Popen([python, __file__, "--serve"])
    try:
        sys.exit(child.wait())
    except KeyboardInterrupt:
        try:
            child.wait(timeout=4)
        except subprocess.TimeoutExpired:
            child.terminate()
            child.wait()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
