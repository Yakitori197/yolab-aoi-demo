import hashlib

import numpy as np
import pytest

from aoi.detect import Detector, rules
from aoi.generate import KINDS, PRODUCTS, generate, golden, sample


def test_reproducible_files(tmp_path):
    def hashes(root):
        generate(root, seed=83)
        return {p.relative_to(root): hashlib.sha256(p.read_bytes()).digest()
                for p in root.rglob("*") if p.is_file()}
    first = hashes(tmp_path / "first")
    assert len(first) == 419
    assert first == hashes(tmp_path / "again")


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
def test_defect_location_and_class(product, kind):
    base = golden(product)
    detector = Detector(base, rules(product))
    hits = 0
    for seed in range(10):
        image, mark = sample(base, kind, np.random.default_rng(seed))
        result, heat = detector.inspect(image)
        assert heat.shape == image.shape
        for defect in result["defects"]:
            x, y, w, h = defect["box"]
            overlap = mark[y:y+h, x:x+w].sum()
            if defect["kind"] == kind and overlap >= mark.sum() * 0.5 and w*h <= 12*mark.sum():
                hits += 1
                break
    assert hits >= 8


@pytest.mark.parametrize("content", ["[", "[other]", "[RING-042]\ndifference='bad'",
                                    "[RING-042]\ndifference=0"])
def test_bad_configuration(tmp_path, content):
    path = tmp_path / "invalid.toml"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError, match="無法載入 RING-042 產品設定"):
        rules("RING-042", path)
