import asyncio
import io
from pathlib import Path

import httpx
import pytest
import trimesh
from PIL import Image

from app.core import job_manager
from app.core.job_manager import run_generation_job
from app.db.database import init_db
from app.main import app
from app.services.mesh_stats import process_and_validate_mesh


def test_demo_mode_is_rejected():
    async def _run():
        init_db()
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            res = await client.post(
                "/api/generate",
                json={
                    "demo_mode": True,
                    "demo_sample_id": "sculptural_vessel",
                    "quality_preset": "standard",
                    "remove_background": False,
                },
            )
            assert res.status_code == 422

    asyncio.run(_run())


def test_mesh_validation_corrects_reversed_watertight_mesh(tmp_path: Path):
    raw_path = tmp_path / "reversed.glb"
    output_path = tmp_path / "normalized.glb"
    mesh = trimesh.creation.box()
    mesh.invert()
    raw_path.write_bytes(mesh.export(file_type="glb"))

    result = process_and_validate_mesh(raw_path, output_path)
    normalized = trimesh.load(str(output_path), force="mesh")

    assert normalized.is_watertight
    assert normalized.is_winding_consistent
    assert normalized.is_volume
    assert result.validation_details["print_ready"] is True


def test_generation_export_and_delete(monkeypatch: pytest.MonkeyPatch):
    def fake_reconstruct(
        *,
        processed_image_path: Path,
        raw_output_path: Path,
        quality_preset: str = "standard",
    ) -> Path:
        raw_output_path.parent.mkdir(parents=True, exist_ok=True)
        mesh = trimesh.creation.box(extents=[1.0, 1.0, 1.0])
        raw_output_path.write_bytes(mesh.export(file_type="glb"))
        return raw_output_path

    monkeypatch.setattr(job_manager, "select_reconstruction_backend", lambda: "triposr")
    monkeypatch.setattr(job_manager.triposr_service, "reconstruct", fake_reconstruct)

    buf = io.BytesIO()
    Image.new("RGB", (128, 128), (180, 120, 80)).save(buf, format="PNG")
    buf.seek(0)

    async def _run():
        init_db()
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            up_res = await client.post(
                "/api/upload",
                files={"file": ("sample.png", buf.getvalue(), "image/png")},
            )
            assert up_res.status_code == 200
            image_id = up_res.json()["image_id"]

            gen_res = await client.post(
                "/api/generate",
                json={
                    "image_id": image_id,
                    "demo_mode": False,
                    "quality_preset": "standard",
                    "remove_background": False,
                },
            )
            assert gen_res.status_code == 200
            job_id = gen_res.json()["job_id"]

            run_generation_job(job_id)

            status_res = await client.get(f"/api/status/{job_id}")
            assert status_res.status_code == 200
            status_data = status_res.json()
            assert status_data["status"] == "COMPLETED"
            model_id = status_data["model_id"]
            assert model_id is not None

            meta_res = await client.get(f"/api/models/{model_id}")
            assert meta_res.status_code == 200
            meta = meta_res.json()
            assert meta["is_demo"] is False
            assert meta["polygon_count"] > 0
            assert meta["vertex_count"] > 0

            for fmt in ("glb", "obj", "stl"):
                exp_res = await client.get(f"/api/export/{model_id}/{fmt}")
                assert exp_res.status_code == 200
                assert len(exp_res.content) > 0

            stl_scaled = await client.get(f"/api/export/{model_id}/stl?scale_mm=50")
            assert stl_scaled.status_code == 200
            stl_mesh = trimesh.load(io.BytesIO(stl_scaled.content), file_type="stl")
            assert stl_mesh.is_watertight
            assert abs(float(max(stl_mesh.extents)) - 50.0) < 1e-3
            assert abs(float(stl_mesh.bounds[0][2])) < 1e-3

            bad_exp = await client.get(f"/api/export/{model_id}/fbx")
            assert bad_exp.status_code == 422

            del_res = await client.delete(f"/api/models/{model_id}")
            assert del_res.status_code == 200
            assert del_res.json()["deleted"] is True

    asyncio.run(_run())


def test_multiview_and_text_to_3d_routing(monkeypatch: pytest.MonkeyPatch):
    reconstruction_inputs: list[Path] = []
    text_prompts: list[str] = []

    def fake_single(
        *,
        processed_image_path: Path,
        raw_output_path: Path,
        quality_preset: str = "standard",
    ) -> Path:
        reconstruction_inputs.append(processed_image_path)
        raw_output_path.parent.mkdir(parents=True, exist_ok=True)
        mesh = trimesh.creation.box(extents=[1.0, 1.0, 1.0])
        raw_output_path.write_bytes(mesh.export(file_type="glb"))
        return raw_output_path

    def fake_text_to_image(prompt: str, output_path: Path) -> Path:
        text_prompts.append(prompt)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (128, 128), (120, 160, 200)).save(output_path, format="PNG")
        return output_path

    monkeypatch.setattr(job_manager, "select_reconstruction_backend", lambda: "triposr")
    monkeypatch.setattr(job_manager.triposr_service, "reconstruct", fake_single)
    monkeypatch.setattr(
        job_manager.triposr_service,
        "reconstruct_multiview",
        lambda **kwargs: pytest.fail("TripoSR must use a single primary view"),
    )
    monkeypatch.setattr(
        job_manager,
        "create_multiview_visual_hull",
        lambda *args, **kwargs: pytest.fail("TripoSR uploads must not use visual-hull fusion"),
        raising=False,
    )
    monkeypatch.setattr(
        job_manager.text_to_image_service, "generate_reference_image", fake_text_to_image
    )

    buf = io.BytesIO()
    Image.new("RGB", (128, 128), (180, 120, 80)).save(buf, format="PNG")

    async def _run():
        init_db()
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            up1 = await client.post(
                "/api/upload",
                files={"file": ("view1.png", buf.getvalue(), "image/png")},
            )
            up2 = await client.post(
                "/api/upload",
                files={"file": ("view2.png", buf.getvalue(), "image/png")},
            )
            assert up1.status_code == 200 and up2.status_code == 200
            id1, id2 = up1.json()["image_id"], up2.json()["image_id"]

            mv_res = await client.post(
                "/api/generate",
                json={
                    "image_ids": [id1, id2],
                    "quality_preset": "standard",
                    "remove_background": False,
                    "demo_mode": False,
                },
            )
            assert mv_res.status_code == 200
            mv_job_id = mv_res.json()["job_id"]
            run_generation_job(mv_job_id)
            assert reconstruction_inputs[0].name == f"{id1}_preprocessed.png"

            t2i_res = await client.post(
                "/api/generate",
                json={
                    "text_prompt": "ceramic coffee mug",
                    "quality_preset": "standard",
                    "remove_background": False,
                    "demo_mode": False,
                },
            )
            assert t2i_res.status_code == 200
            t2i_job_id = t2i_res.json()["job_id"]
            run_generation_job(t2i_job_id)
            assert text_prompts == ["ceramic coffee mug"]

    asyncio.run(_run())
