"""以獨立亂數串流建立兩個產品的合成資料。"""
import argparse
import csv
from pathlib import Path

import cv2
import numpy as np

PRODUCTS = ("RING-042", "BUSH-018")
KINDS = ("ok", "scratch", "pit", "chip")
SIZE = 256
SEED = 4218


def golden(product):
    y, x = np.mgrid[:SIZE, :SIZE]
    radius = np.hypot(x - 128, y - 128)
    if product == "RING-042":
        mask = (radius <= 84) & (radius >= 36)
        surface = 145 + 25 * (128 - y) / 84 + 8 * np.cos(radius * 1.8)
        surface += 25 * np.exp(-((radius - 81) / 2) ** 2)
    elif product == "BUSH-018":
        # 側視圓柱和兩端可見的橢圓面。
        mask = (np.maximum(abs(x - 128) - 69, 0) / 15) ** 2 + ((y - 128) / 49) ** 2 <= 1
        surface = 110 + 88 * np.exp(-((y - 114) / 32) ** 2) + 4 * np.cos(x * 1.3)
        end = ((x - 197) / 14) ** 2 + ((y - 128) / 48) ** 2
        surface = np.where(end < 1, 125 - 45 * (end < 0.45), surface)
    else:
        raise ValueError("未知產品")
    return np.where(mask, surface, 31 + x / 100 + y / 150).astype(np.uint8)


def sample(base, kind, rng, *, contrast_range=(18, 86)):
    image = base.astype(np.float32)
    material = (base > 65).astype(np.uint8)
    distance = cv2.distanceTransform(material, cv2.DIST_L2, 5)
    mark = np.zeros_like(base)
    if kind == "ok":
        # 允收表面痕跡不屬於瑕疵，真值遮罩維持空白。
        ys, xs = np.where(distance > 10)
        idx = rng.integers(len(xs))
        x, y = int(xs[idx]), int(ys[idx])
        trace = np.zeros_like(base)
        if rng.random() < 0.5:
            cv2.line(trace, (x - 5, y), (x + 5, y + 2), 1, 1)
        else:
            cv2.circle(trace, (x, y), 2, 1, -1)
        image[trace > 0] -= rng.uniform(9, 22)
    else:
        candidates = (distance > 0) & (distance <= 1) if kind == "chip" else distance > 18
        ys, xs = np.where(candidates)
        idx = rng.integers(len(xs))
        center = int(xs[idx]), int(ys[idx])
        if kind == "scratch":
            angle = rng.uniform(0, np.pi)
            vector = np.rint(rng.uniform(8, 15) * np.array([np.cos(angle), np.sin(angle)])).astype(int)
            cv2.line(mark, tuple(center - vector), tuple(center + vector), 1, int(rng.integers(2, 4)))
        else:
            cv2.circle(mark, center, int(rng.integers(3, 7) if kind == "pit" else rng.integers(5, 11)), 1, -1)
        marked = (mark * material).astype(bool)
        if kind == "chip":
            image[marked] = 33
        else:
            contrast = rng.uniform(*contrast_range)
            image[marked] += contrast if kind == "pit" and rng.random() < 0.5 else -contrast
    image *= rng.uniform(0.94, 1.06)
    image += rng.uniform(-10, 10) + rng.normal(0, rng.uniform(1, 4), image.shape)
    dx, dy = rng.integers(-4, 5, 2)
    matrix = np.float32([[1, 0, dx], [0, 1, dy]])
    image = cv2.warpAffine(np.uint8(np.clip(image, 0, 255)), matrix, (SIZE, SIZE), borderMode=cv2.BORDER_REPLICATE)
    return image, cv2.warpAffine(mark * material, matrix, (SIZE, SIZE))


def write_png(path, image):
    path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imencode(".png", image)[1].tofile(path)


def generate(root, seed=SEED):
    rows = []
    for p, product in enumerate(PRODUCTS):
        base = golden(product)
        write_png(root / "golden" / f"{product}.png", base)
        for s, (split, count) in enumerate((("train", 16), ("validation", 12), ("test", 24))):
            for k, kind in enumerate(KINDS):
                for i in range(count):
                    rng = np.random.default_rng([seed, p, s, k, i])
                    image, mask = sample(base, kind, rng)
                    path = Path(split, product, f"{kind}-{i:03}.png")
                    write_png(root / path, image)
                    mask_path = ""
                    if kind != "ok":
                        mask_path = (Path("masks") / path).as_posix()
                        write_png(root / mask_path, mask * 255)
                    rows.append((split, product, kind, path.as_posix(), mask_path))
    with (root / "manifest.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(("split", "product", "kind", "path", "mask_path"))
        writer.writerows(rows)
    print(f"seed={seed} images={len(rows)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path("data"))
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    generate(args.root, args.seed)
