import argparse
import csv
import platform
from collections import Counter
from pathlib import Path

import numpy as np

from .detect import Detector, read_image, rules
from .generate import PRODUCTS, KINDS


def cpu_name():
    if platform.system() == "Windows":
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            return winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
    path = Path("/proc/cpuinfo")
    if path.exists():
        for line in path.read_text().splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    return platform.processor() or platform.machine()


def evaluate(root, output):
    detectors = {p: Detector(read_image(root / "golden" / f"{p}.png"), rules(p)) for p in PRODUCTS}
    counts = Counter()
    classified = Counter()
    times = []
    with (root / "manifest.csv").open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            if row["split"] != "test":
                continue
            truth = row["kind"]
            result, _ = detectors[row["product"]].inspect(read_image(root / row["path"]))
            counts[truth, result["verdict"]] += 1
            classified[truth] += any(d["kind"] == truth for d in result["defects"])
            times.append(result["ms"])
    fp, tn = counts["ok", "NG"], counts["ok", "OK"]
    tp = sum(counts[k, "NG"] for k in KINDS[1:])
    fn = len(times) - tp - tn - fp

    def rate(a, n):
        return f"{a}/{n}（{a/n:.2%}）"

    lines = ["# 合成影像測試集評估", "", f"兩款工件，共 {len(times)} 張。以下均為逐張判定。", "",
             "| 真值＼判定 | OK | NG |", "| --- | ---: | ---: |",
             f"| OK | {tn} | {fp} |", f"| NG | {fn} | {tp} |", "",
             f"- NG 偵出率 {rate(tp, tp+fn)}", f"- OK 誤判率 {rate(fp, tn+fp)}", "",
             "| 真實瑕疵 | 判為 NG | 有框分類正確 |", "| --- | ---: | ---: |"]
    for kind, name in zip(KINDS[1:], ("刮痕", "凹點／異物", "缺角")):
        n = counts[kind, "OK"] + counts[kind, "NG"]
        lines.append(f"| {name} | {rate(counts[kind, 'NG'], n)} | {rate(classified[kind], n)} |")
    lines += ["", f"CPU：{cpu_name()}。影像 256 × 256 灰階。單張序列執行，含對位到區塊分類與熱點計算，排除讀檔及樣板載入。",
              f"中位數 {np.median(times):.3f} ms，P95 {np.percentile(times, 95):.3f} ms。", "",
              "重跑方式見 README。合成影像測試結果無法代表產線良率。"]
    output.parent.mkdir(parents=True, exist_ok=True)
    report = "\n".join(lines) + "\n"
    output.write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path("data"))
    parser.add_argument("--output", type=Path, default=Path("docs/metrics.md"))
    args = parser.parse_args()
    evaluate(args.root, args.output)
