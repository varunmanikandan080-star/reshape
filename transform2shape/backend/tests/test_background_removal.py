import sys
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

import pytest
from PIL import Image

from app.services import background_removal


def _install_rembg_stub(
    monkeypatch: pytest.MonkeyPatch,
    new_session: Callable[[str], object],
    remove: Callable[[Image.Image, object], Image.Image],
) -> None:
    rembg_stub = ModuleType("rembg")
    setattr(rembg_stub, "new_session", new_session)
    setattr(rembg_stub, "remove", remove)
    monkeypatch.setitem(sys.modules, "rembg", rembg_stub)


def test_background_removal_writes_rgba_png_and_reuses_u2net_session(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_path = tmp_path / "source.jpg"
    Image.new("RGB", (8, 6), (30, 40, 50)).save(source_path)
    source_bytes = source_path.read_bytes()
    session = object()
    session_models: list[str] = []
    remove_sessions: list[object] = []

    def new_session(model_name: str) -> object:
        session_models.append(model_name)
        return session

    def remove(image: Image.Image, session: object) -> Image.Image:
        assert image.mode == "RGBA"
        remove_sessions.append(session)
        result = Image.new("RGBA", image.size, (30, 40, 50, 0))
        result.putpixel((4, 3), (30, 40, 50, 255))
        return result

    _install_rembg_stub(monkeypatch, new_session, remove)
    monkeypatch.setattr(background_removal, "_rembg_session", None)
    monkeypatch.setattr(background_removal, "is_rembg_available", lambda: True)

    outputs = [tmp_path / "first.png", tmp_path / "second.png"]
    for output_path in outputs:
        result_path, warning = background_removal.remove_background_if_requested(
            source_path, output_path, True
        )
        assert result_path == output_path
        assert warning is None
        with Image.open(result_path) as result:
            assert result.format == "PNG"
            assert result.mode == "RGBA"
            assert result.size == (8, 6)
            assert result.getchannel("A").getextrema() == (0, 255)

    assert session_models == ["u2net"]
    assert remove_sessions == [session, session]
    assert source_path.read_bytes() == source_bytes


def test_exif_orientation_is_applied_before_inference(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_path = tmp_path / "rotated.jpg"
    exif = Image.Exif()
    exif[274] = 6
    Image.new("RGB", (4, 2), (30, 40, 50)).save(source_path, exif=exif)
    inference_sizes: list[tuple[int, int]] = []

    def remove(image: Image.Image, session: object) -> Image.Image:
        inference_sizes.append(image.size)
        result = Image.new("RGBA", image.size, (30, 40, 50, 0))
        result.putpixel((0, 0), (30, 40, 50, 255))
        return result

    monkeypatch.setattr(background_removal, "_rembg_session", None)
    monkeypatch.setattr(background_removal, "is_rembg_available", lambda: True)
    _install_rembg_stub(monkeypatch, lambda model_name: object(), remove)
    output_path = tmp_path / "output.png"

    background_removal.remove_background_if_requested(
        source_path, output_path, True
    )

    assert inference_sizes == [(2, 4)]
    with Image.open(output_path) as result:
        assert result.size == (2, 4)


def test_disabled_background_removal_returns_source_without_loading_rembg(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_path = tmp_path / "source.png"
    monkeypatch.setattr(background_removal, "is_rembg_available", lambda: False)

    result_path, warning = background_removal.remove_background_if_requested(
        source_path, tmp_path / "output.png", False
    )

    assert result_path == source_path
    assert warning is None


def test_missing_rembg_dependency_fails_explicitly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(background_removal, "is_rembg_available", lambda: False)

    with pytest.raises(RuntimeError, match="rembg or onnxruntime is unavailable"):
        background_removal.remove_background_if_requested(
            tmp_path / "source.png", tmp_path / "output.png", True
        )


def test_fully_opaque_result_is_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_path = tmp_path / "source.png"
    Image.new("RGB", (4, 4), (30, 40, 50)).save(source_path)
    monkeypatch.setattr(background_removal, "_rembg_session", None)
    monkeypatch.setattr(background_removal, "is_rembg_available", lambda: True)
    _install_rembg_stub(
        monkeypatch,
        lambda model_name: object(),
        lambda image, session: image.copy(),
    )
    output_path = tmp_path / "output.png"

    with pytest.raises(RuntimeError, match="no transparent pixels"):
        background_removal.remove_background_if_requested(
            source_path, output_path, True
        )

    assert not output_path.exists()
