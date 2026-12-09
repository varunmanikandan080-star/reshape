from app.config import settings
from app.services.blip3d_service import BLIP3DService


def test_blip3d_is_not_selected_for_cpu_only_inference(monkeypatch):
    monkeypatch.setattr(settings, "BLIP3D_REPO_PATH", "/available/blip3d")
    monkeypatch.setattr(settings, "BLIP3D_SS_CHECKPOINT", "ss.ckpt")
    monkeypatch.setattr(settings, "BLIP3D_SHAPE_CHECKPOINT", "shape.ckpt")
    monkeypatch.setattr(settings, "BLIP3D_TEX_CHECKPOINT", "tex.ckpt")
    monkeypatch.setattr(settings, "BLIP3D_DEVICE", "cpu")
    monkeypatch.setattr(
        "app.services.blip3d_service.Path.exists", lambda _path: True
    )

    available, message = BLIP3DService().check_availability()

    assert not available
    assert "unavailable in CPU-only mode" in message
