import io

import httpx
import numpy as np
import pytest
from PIL import Image

from aoi.generate import generate
from aoi.web import LIMIT, create_app


@pytest.fixture(scope="module")
def data(tmp_path_factory):
    path = tmp_path_factory.mktemp("web")
    generate(path)
    return path


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client(data):
    app = create_app(data)
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                     base_url="http://test") as session:
            yield session


@pytest.mark.anyio
@pytest.mark.parametrize(("name", "fmt", "verdict"), [("ok", "JPEG", "OK"), ("scratch", "PNG", "NG")])
async def test_upload(client, data, name, fmt, verdict):
    encoded = io.BytesIO()
    with Image.open(data / "test/RING-042" / f"{name}-000.png") as image:
        image.save(encoded, format=fmt)
    response = await client.post("/api/upload/RING-042", content=encoded.getvalue())
    assert response.status_code == 200
    result = response.json()
    assert result["verdict"] == verdict
    assert result["overlay"].startswith("data:image/png;")
    assert bool(result["defects"]) == (verdict == "NG")


@pytest.mark.anyio
@pytest.mark.parametrize(("body", "status", "detail"), [
    (b"GIF89a", 415, "PNG 或 JPEG"), (b"x" * (LIMIT + 1), 413, "超過 5 MiB")],
    ids=["wrong-format", "too-large"])
async def test_upload_errors(client, body, status, detail):
    response = await client.post("/api/upload/RING-042", content=body, headers={"Content-Type":"image/png"})
    assert response.status_code == status
    assert detail in response.json()["detail"]


@pytest.mark.anyio
@pytest.mark.parametrize("source", ["gray", "black", "white", "noise", "wrong-product"])
async def test_mismatched_product(client, data, source):
    if source == "wrong-product":
        payload = (data / "test/BUSH-018/ok-000.png").read_bytes()
    else:
        if source == "noise":
            pixels = np.random.default_rng(42).integers(256, size=(256, 256), dtype=np.uint8)
            image = Image.fromarray(pixels)
        else:
            image = Image.new("L", (256, 256), {"gray": 128, "black": 0, "white": 255}[source])
        buf = io.BytesIO()
        image.save(buf, format="PNG")
        payload = buf.getvalue()
    response = await client.post("/api/upload/RING-042", content=payload)
    assert response.status_code == 422
    assert response.json() == {"detail": "影像和所選產品樣板不符，請確認產品與取像位置。"}


@pytest.mark.anyio
async def test_batch(client):
    result = (await client.post("/api/batch")).json()
    rows = result["rows"]
    assert result["total"] == len(rows) == 24
    assert result["matched"] == sum((r["truth"] == "ok") == (r["verdict"] == "OK") for r in rows) == 22
    assert result["truth_ok"] == sum(r["truth"] == "ok" for r in rows) == 6
    assert result["truth_ng"] == len(rows) - result["truth_ok"] == 18
    assert len({r["id"] for r in rows}) == 24
    assert result["ok"] == sum(r["verdict"] == "OK" for r in rows)
    assert result["yield_percent"] == pytest.approx(100 * result["ok"] / len(rows))
    assert any(r["missed"] for r in rows)
    assert all(r["missed"] == (r["truth"] != "ok" and r["verdict"] == "OK") for r in rows)
