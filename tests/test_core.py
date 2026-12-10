import hashlib

import numpy as np
import pytest

from aoi.detect import Detector, rules
from aoi.evaluate import localized
from aoi.generate import KINDS, PRODUCTS, generate, golden, sample


def test_reproducible_files(tmp_path):
    def hashes(root):
        generate(root, seed=83)
        return {p.relative_to(root): hashlib.sha256(p.read_bytes()).digest()
                for p in root.rglob("*") if p.is_file()}
    first = hashes(tmp_path / "first")
    assert len(first) == 419 + 312
    assert first == hashes(tmp_path / "again")


@pytest.mark.parametrize(("kind", "box", "expected"), [
    ("pit", [0, 0, 4, 4], False),       # 同類別，位置錯
    ("scratch", [8, 8, 4, 4], False),   # 位置對，類別錯
    ("pit", [8, 8, 4, 1], False),       # 只涵蓋四分之一
    ("pit", [8, 8, 4, 2], True),        # 恰好一半
    ("pit", [0, 0, 24, 24], False),     # 過大的框
])
def test_localized(kind, box, expected):
    mask = np.zeros((24, 24), np.uint8)
    mask[8:12, 8:12] = 255
    assert localized([{"kind": kind, "box": box}], "pit", mask) == expected


@pytest.mark.parametrize("product", PRODUCTS)
def test_normal_variation(product):
    base = golden(product)
    detector = Detector(base, rules(product))
    failures = 0
    for seed in range(100, 160):
        image, _ = sample(base, "ok", np.random.default_rng(seed))
        failures += detector.inspect(image)[0]["verdict"] == "NG"
    assert failures / 60 <= 0.05


@pytest.mark.parametrize("product", PRODUCTS)
@pytest.mark.parametrize("kind", KINDS[1:])
def test_clear_defect_location_and_class(product, kind):
    base = golden(product)
    detector = Detector(base, rules(product))
    hits = 0
    for seed in range(10):
        image, mark = sample(base, kind, np.random.default_rng(seed), contrast_range=(30, 86))
        result, heat = detector.inspect(image)
        assert heat.shape == image.shape
        for defect in result["defects"]:
            x, y, w, h = defect["box"]
            overlap = mark[y:y+h, x:x+w].sum()
            if defect["kind"] == kind and overlap >= mark.sum() * 0.5 and w*h <= 12*mark.sum():
                hits += 1
                break
    assert hits >= 8


@pytest.mark.parametrize("product", PRODUCTS)
def test_contrast_changes_detection(product):
    base = golden(product)
    detector = Detector(base, rules(product))
    results = []
    masks = []
    for contrast in (18, 60):
        image, mask = sample(base, "pit", np.random.default_rng(42),
                             contrast_range=(contrast, contrast))
        results.append(detector.inspect(image)[0]["verdict"])
        masks.append(mask)
    assert np.array_equal(*masks)
    assert results == ["OK", "NG"]


@pytest.mark.parametrize("content", ["[", "[other]", "[RING-042]\ndifference='bad'",
                                    "[RING-042]\ndifference=0"])
def test_bad_configuration(tmp_path, content):
    path = tmp_path / "invalid.toml"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError, match="無法載入 RING-042 產品設定"):
        rules("RING-042", path)
