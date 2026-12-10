"""本機展示介面。檢測只讀產品樣板與待測像素。"""
import base64
import io
from contextlib import asynccontextmanager
from pathlib import Path

import cv2
import numpy as np
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, UnidentifiedImageError

from .detect import Detector, read_image, rules
from .generate import KINDS, PRODUCTS, SIZE

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 5 * 1024 * 1024
EXAMPLES = {f"{p}_{k}-{i:03}": (p, k, f"{k}-{i:03}.png")
            for p in PRODUCTS for k in KINDS for i in (0, 2, 7)}


def png_uri(image):
    encoded = cv2.imencode(".png", image)[1]
    return "data:image/png;base64," + base64.b64encode(encoded).decode("ascii")


def create_app(data):
    detectors = {}

    @asynccontextmanager
    async def lifespan(app):
        for product in PRODUCTS:
            template = read_image(data / "golden" / f"{product}.png")
            unit = Detector(template, rules(product))
            unit.inspect(template)
            detectors[product] = unit
        yield

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

    def detector(product):
        if product not in PRODUCTS:
            raise HTTPException(404, "找不到這個產品")
        return detectors[product]

    def example(key):
        if key not in EXAMPLES:
            raise HTTPException(404, "找不到這張範例")
        product, _, filename = EXAMPLES[key]
        return data / "test" / product / filename

    def inspect(product, image):
        try:
            result, heat = detector(product).inspect(image)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        level = np.clip(heat.astype(np.float32) / 65, 0, 1)[..., None]
        gray = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
        colors = cv2.applyColorMap(np.uint8(level[:, :, 0] * 255), cv2.COLORMAP_INFERNO)
        overlay = np.uint8(gray * (1 - level) + colors * level)
        return dict(**result, original=png_uri(image), overlay=png_uri(overlay))

    @app.get("/api/examples")
    def examples():
        return [dict(id=key, product=p, kind=k, file=name)
                for key, (p, k, name) in EXAMPLES.items()]

    @app.get("/api/image/{key}")
    def thumbnail(key: str):
        return FileResponse(example(key), media_type="image/png")

    @app.get("/api/inspect/{key}")
    def inspect_example(key: str):
        path = example(key)
        return inspect(EXAMPLES[key][0], read_image(path))

    @app.post("/api/upload/{product}")
    async def upload(product: str, request: Request):
        detector(product)
        content = bytearray()
        async for chunk in request.stream():
            if len(content) + len(chunk) > LIMIT:
                raise HTTPException(413, "影像超過 5 MiB，請縮小檔案後再上傳。")
            content.extend(chunk)
        try:
            with Image.open(io.BytesIO(content), formats=("PNG", "JPEG")) as header:
                if header.size != (SIZE, SIZE):
                    raise HTTPException(422, "影像須為 256 × 256 像素，請對照所選產品樣板。")
                image = np.asarray(header.convert("L"))
        except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
            raise HTTPException(415, "請上傳可讀取的 PNG 或 JPEG 影像。") from exc
        return inspect(product, image)

    @app.post("/api/batch")
    def batch():
        rows = []
        for key, (product, kind, name) in EXAMPLES.items():
            result, _ = detector(product).inspect(read_image(example(key)))
            rows.append(dict(id=key, product=product, truth=kind, file=name, **result,
                             missed=kind != "ok" and result["verdict"] == "OK"))
        ok = sum(row["verdict"] == "OK" for row in rows)
        normal = sum(row["truth"] == "ok" for row in rows)
        matched = sum((row["truth"] == "ok") == (row["verdict"] == "OK") for row in rows)
        return dict(rows=rows, total=len(rows), ok=ok, yield_percent=100 * ok / len(rows),
                    matched=matched, truth_ok=normal, truth_ng=len(rows) - normal)

    @app.get("/")
    @app.get("/batch")
    def page():
        return FileResponse(ROOT / "static/index.html")

    app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
    return app


app = create_app(ROOT / "data/demo")
