from __future__ import annotations

import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from PIL import Image

from app.services.sf3d_service import SF3DService


def _install_sf3d_stubs(
    monkeypatch: pytest.MonkeyPatch,
    repository_path: Path,
    *,
    remove_background: Any = None,
    resize_foreground: Any = None,
    model_class: Any = None,
) -> None:
    (repository_path / "sf3d").mkdir(parents=True, exist_ok=True)
    (repository_path / "sf3d" / "system.py").touch()
    sf3d_package = ModuleType("sf3d")
    sf3d_package.__path__ = [str(repository_path / "sf3d")]
    sf3d_utils = ModuleType("sf3d.utils")
    sf3d_utils.remove_background = remove_background or (
        lambda image, rembg_session: image
    )
    sf3d_utils.resize_foreground = resize_foreground or (lambda image, ratio: image)
    sf3d_system = ModuleType("sf3d.system")
    sf3d_system.SF3D = model_class
    monkeypatch.setitem(sys.modules, "sf3d", sf3d_package)
    monkeypatch.setitem(sys.modules, "sf3d.utils", sf3d_utils)
    monkeypatch.setitem(sys.modules, "sf3d.system", sf3d_system)


class _FakeMesh:
    def export(self, output_path: str, include_normals: bool) -> None:
        assert include_normals
        Path(output_path).write_bytes(b"glb")


class _FakeModel:
    def __init__(self) -> None:
        self.run_calls: list[tuple[Image.Image, dict[str, Any]]] = []

    def to(self, device: str) -> _FakeModel:
        return self

    def eval(self) -> _FakeModel:
        return self

    def run_image(self, image: Image.Image, **kwargs: Any) -> tuple[_FakeMesh, dict]:
        self.run_calls.append((image, kwargs))
        return _FakeMesh(), {}


def test_reconstruct_loads_sf3d_once_and_exports_textured_glb(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repository_path = tmp_path / "SF3D"
    monkeypatch.setenv("SF3D_REPO_PATH", str(repository_path))
    monkeypatch.setattr("app.services.sf3d_service.settings.DEVICE", "cpu")
    monkeypatch.setenv("SF3D_USE_CPU", "0")
    import torch

    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    monkeypatch.setattr(SF3DService, "_prepare_image", lambda self, path: Image.new(
        "RGBA", (16, 16), (40, 50, 60, 255)
    ))
    model = _FakeModel()
    model_loads: list[tuple[str, str, str]] = []

    class FakeSF3D:
        @staticmethod
        def from_pretrained(
            model_id: str, config_name: str, weight_name: str
        ) -> _FakeModel:
            model_loads.append((model_id, config_name, weight_name))
            return model

    _install_sf3d_stubs(monkeypatch, repository_path, model_class=FakeSF3D)
    service = SF3DService()
    source_path = tmp_path / "source.png"
    Image.new("RGBA", (16, 16), (40, 50, 60, 255)).save(source_path)
    outputs = [tmp_path / "first.glb", tmp_path / "second.glb"]

    for output_path in outputs:
        assert service.reconstruct(source_path, output_path) == output_path
        assert output_path.read_bytes() == b"glb"
        assert not output_path.with_name(f"{output_path.stem}.tmp.glb").exists()

    assert service._active_device == "cpu"
    assert model_loads == [
        ("stabilityai/stable-fast-3d", "config.yaml", "model.safetensors")
    ]
    assert [call[1] for call in model.run_calls] == [
        {
            "bake_resolution": 1024,
            "remesh": "none",
            "vertex_count": -1,
        },
        {
            "bake_resolution": 1024,
            "remesh": "none",
            "vertex_count": -1,
        },
    ]


def test_opaque_input_uses_u2net_and_resizes_foreground(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repository_path = tmp_path / "SF3D"
    monkeypatch.setenv("SF3D_REPO_PATH", str(repository_path))
    session = object()
    session_models: list[str] = []
    removed_images: list[Image.Image] = []
    resized_images: list[tuple[Image.Image, float]] = []
    output_image = Image.new("RGBA", (8, 8), (40, 50, 60, 0))
    output_image.putpixel((4, 4), (40, 50, 60, 255))
    rembg_stub = ModuleType("rembg")
    rembg_stub.new_session = lambda model_name: (
        session_models.append(model_name) or session
    )

    def remove_background(image: Image.Image, rembg_session: object) -> Image.Image:
        assert rembg_session is session
        removed_images.append(image)
        return output_image

    def resize_foreground(image: Image.Image, ratio: float) -> Image.Image:
        resized_images.append((image, ratio))
        return image

    _install_sf3d_stubs(
        monkeypatch,
        repository_path,
        remove_background=remove_background,
        resize_foreground=resize_foreground,
    )
    monkeypatch.setitem(sys.modules, "rembg", rembg_stub)
    source_path = tmp_path / "opaque.png"
    Image.new("RGB", (4, 6), (40, 50, 60)).save(source_path)

    result = SF3DService()._prepare_image(source_path)

    assert result.mode == "RGBA"
    assert session_models == ["u2net"]
    assert len(removed_images) == 1
    assert resized_images == [(output_image, 0.85)]


def test_missing_official_source_is_reported_without_loading_model(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SF3D_REPO_PATH", str(tmp_path / "missing-SF3D"))
    service = SF3DService()

    available, message = service.check_availability()

    assert not available
    assert "Stable Fast 3D source was not found" in message


def test_fully_transparent_input_is_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repository_path = tmp_path / "SF3D"
    monkeypatch.setenv("SF3D_REPO_PATH", str(repository_path))
    _install_sf3d_stubs(monkeypatch, repository_path)
    source_path = tmp_path / "empty.png"
    Image.new("RGBA", (8, 8), (0, 0, 0, 0)).save(source_path)

    with pytest.raises(ValueError, match="no visible foreground"):
        SF3DService()._prepare_image(source_path)


def test_select_reconstruction_backend_auto_prefers_sf3d_when_available(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.core import job_manager

    monkeypatch.setattr(job_manager.settings, "RECONSTRUCTION_BACKEND", "auto")
    monkeypatch.setattr(
        job_manager.sf3d_service, "check_availability", lambda: (True, "ready")
    )
    assert job_manager.select_reconstruction_backend() == "sf3d"

    monkeypatch.setattr(
        job_manager.sf3d_service, "check_availability", lambda: (False, "missing")
    )
    assert job_manager.select_reconstruction_backend() == "triposr"


def test_select_reconstruction_backend_explicit_override(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.core import job_manager

    monkeypatch.setattr(job_manager.settings, "RECONSTRUCTION_BACKEND", "sf3d")
    monkeypatch.setattr(
        job_manager.sf3d_service, "check_availability", lambda: (False, "missing")
    )
    assert job_manager.select_reconstruction_backend() == "sf3d"

    monkeypatch.setattr(job_manager.settings, "RECONSTRUCTION_BACKEND", "triposr")
    assert job_manager.select_reconstruction_backend() == "triposr"
