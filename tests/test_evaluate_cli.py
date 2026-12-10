import os
import subprocess
import sys

from aoi.generate import generate


def test_evaluate_cp1252_console(tmp_path):
    data = tmp_path / "data"
    output = tmp_path / "metrics.md"
    generate(data)
    result = subprocess.run(
        [sys.executable, "-m", "aoi.evaluate", "--root", str(data), "--output", str(output)],
        env={**os.environ, "PYTHONIOENCODING": "cp1252"},
        capture_output=True,
    )
    assert result.returncode == 0, result.stderr.decode("utf-8", errors="replace")
    report = output.read_bytes().decode("utf-8")
    assert report.startswith("# 合成影像測試集評估")
    assert result.stdout.decode("utf-8").splitlines() == (report + "\n").splitlines()
