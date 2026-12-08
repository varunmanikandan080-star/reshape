import asyncio
from io import BytesIO
import httpx
import numpy as np
from PIL import Image
import trimesh
from app.db.database import init_db
from app.main import app
from app.services.mesh_stats import process_and_validate_mesh


def _make_png_bytes(width: int = 256, height: int = 256, color=(140, 160, 200)) -> bytes:
    img = Image.new("RGB", (width, height), color=color)
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_reject_invalid_extension():
    async def _run():
        init_db()
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            res = await client.post(
                "/api/upload",
                files={"file": ("malware.exe", b"not an image", "application/octet-stream")},
            )
            assert res.status_code == 422
            assert res.json()["error"] == "VALIDATION_ERROR"

    asyncio.run(_run())


def test_reject_tiny_image():
    async def _run():
        init_db()
        tiny_bytes = _make_png_bytes(32, 32)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            res = await client.post(
                "/api/upload",
                files={"file": ("tiny.png", tiny_bytes, "image/png")},
            )
            assert res.status_code == 422

    asyncio.run(_run())


def test_accept_valid_image_with_warnings():
    async def _run():
        init_db()
        dark_bytes = _make_png_bytes(128, 128, color=(5, 5, 5))
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            res = await client.post(
                "/api/upload",
                files={"file": ("dark.png", dark_bytes, "image/png")},
            )
            assert res.status_code == 200
            data = res.json()
            assert data["width"] == 128
            assert data["height"] == 128
            assert len(data["warnings"]) >= 1

    asyncio.run(_run())


def test_accept_multiple_images_for_multiview_generation():
    async def _run():
        init_db()
        files = [
            ("files", ("front.png", _make_png_bytes(color=(140, 160, 200)), "image/png")),
            ("files", ("side.png", _make_png_bytes(color=(160, 140, 200)), "image/png")),
        ]
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            res = await client.post("/api/upload/multiple", files=files)
            assert res.status_code == 200
            data = res.json()
            assert data["count"] == 2
            assert len(data["images"]) == 2
            assert all(item["image_id"] for item in data["images"])

    asyncio.run(_run())


def test_mesh_quality_checks_are_not_reported_as_accuracy(tmp_path):
    source_path = tmp_path / "source.glb"
    output_path = tmp_path / "processed.glb"
    trimesh.creation.box().export(source_path)

    result = process_and_validate_mesh(source_path, output_path)

    assert result.validation_details["geometry_checks"] == {
        "finite_vertices": True,
        "nonempty_surface": True,
        "watertight": True,
        "winding_consistent": True,
    }
    assert result.validation_details["accuracy"]["measured"] is False
    assert "ground-truth 3D mesh" in result.validation_details["accuracy"]["reason"]


def test_open_mesh_quality_check_warns_without_claiming_accuracy(tmp_path):
    source_path = tmp_path / "open.glb"
    output_path = tmp_path / "processed.glb"
    mesh = trimesh.creation.box()
    mesh.update_faces(np.arange(len(mesh.faces)) != 0)
    mesh.export(source_path)

    result = process_and_validate_mesh(source_path, output_path)

    assert result.validation_details["geometry_checks"]["watertight"] is False
    assert result.validation_details["geometry_checks"]["winding_consistent"] is True
    assert result.validation_details["accuracy"]["measured"] is False
