import argparse
import sys
import json
import time
import tomllib
from pathlib import Path

import cv2
import numpy as np

CONFIG = Path(__file__).resolve().parents[1] / "config" / "products.toml"


def rules(product, path=CONFIG):
    try:
        with path.open("rb") as file:
            values = tomllib.load(file)[product]
        for key, low, high in (("difference", 1, 255), ("min_area", 1, 65536),
                               ("scratch_ratio", 1, 100), ("edge_distance", 0, 100),
                               ("opening", 1, 15)):
            value = values[key]
            types = (int, float) if key == "scratch_ratio" else (int,)
            if type(value) not in types or not low <= value <= high:
                raise ValueError(f"{key} 應介於 {low} 與 {high}")
        if values["opening"] % 2 == 0:
            raise ValueError("opening 需為奇數")
        return values
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"無法載入 {product} 產品設定（{path.name}）：{exc}") from exc


def read_image(path):
    image = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_GRAYSCALE)
    if image is None:
        raise ValueError(f"無法解碼影像：{path.name}")
    return image


MISMATCH = "影像和所選產品樣板不符，請確認產品與取像位置。"


class Detector:
    def __init__(self, reference, settings):
        self.base = reference.astype(np.float32)
        self.material = (reference > 65).astype(np.uint8)
        self.distance = cv2.distanceTransform(self.material, cv2.DIST_L2, 5)
        self.settings = settings
        diameter = settings["opening"]
        self.kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (diameter, diameter))

    def inspect(self, image):
        start = time.perf_counter_ns()
        if image.shape != self.base.shape or image.dtype != np.uint8:
            raise ValueError("請提供與樣板相同尺寸的 8 位元灰階影像")
        observed = image.astype(np.float32)
        (dx, dy), response = cv2.phaseCorrelate(self.base, observed)
        if response < 0.35:
            raise ValueError(MISMATCH)
        shift = np.float32([[1, 0, round(dx)], [0, 1, round(dy)]])
        size = image.shape[::-1]
        aligned = cv2.warpAffine(self.base, shift, size, borderMode=cv2.BORDER_REPLICATE)
        depth = cv2.warpAffine(self.distance, shift, size)
        # 以背景和工件中位數校正光源增益及偏移，避免少量瑕疵主導校正。
        surface = depth > 2
        if not surface.any() or surface.all():
            raise ValueError(MISMATCH)
        background = depth == 0
        dark = np.median(observed[background])
        ref_dark = np.median(aligned[background])
        gain = (np.median(observed[surface]) - dark) / (np.median(aligned[surface]) - ref_dark)
        if not 0.5 <= gain <= 2:
            raise ValueError(MISMATCH)
        delta = np.abs(observed - ((aligned - ref_dark) * gain + dark))
        heat = np.clip(delta, 0, 255).astype(np.uint8)
        binary = ((heat >= self.settings["difference"]) & (depth > 0)).astype(np.uint8)
        opened = cv2.morphologyEx(binary, cv2.MORPH_OPEN, self.kernel)
        count, labels, stats, _ = cv2.connectedComponentsWithStats(opened)
        defects = []
        for label in range(1, count):
            x, y, w, h, area = map(int, stats[label])
            if area < self.settings["min_area"]:
                continue
            region = labels[y:y+h, x:x+w] == label
            points = np.column_stack(np.where(region)).astype(np.float32)
            sides = cv2.minAreaRect(points)[1]
            ratio = (max(sides) + 1) / (min(sides) + 1)
            edge = depth[y:y+h, x:x+w][region].min()
            if edge <= self.settings["edge_distance"]:
                kind = "chip"
            elif ratio >= self.settings["scratch_ratio"]:
                kind = "scratch"
            else:
                kind = "pit"
            defects.append(dict(kind=kind, box=[x, y, w, h], area=area, aspect=round(ratio, 2)))
        return dict(verdict="NG" if defects else "OK", defects=defects,
                    ms=(time.perf_counter_ns() - start) / 1e6), heat


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("product")
    parser.add_argument("image", type=Path)
    parser.add_argument("--root", type=Path, default=Path("data"))
    args = parser.parse_args()
    settings = rules(args.product)
    detector = Detector(read_image(args.root / "golden" / f"{args.product}.png"), settings)
    print(json.dumps(detector.inspect(read_image(args.image))[0], ensure_ascii=False))
