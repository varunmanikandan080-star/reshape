from __future__ import annotations

import importlib.util
import threading
from pathlib import Path
from typing import TYPE_CHECKING

from PIL import Image, ImageOps

from app.core.logging import logger

if TYPE_CHECKING:
    from rembg.sessions.base import BaseSession


_REMBG_MODEL = "u2net"
_rembg_session: BaseSession | None = None
_session_lock = threading.Lock()


def is_rembg_available() -> bool:
    return all(
        importlib.util.find_spec(module) is not None
        for module in ("rembg", "onnxruntime")
    )


def _get_rembg_session() -> BaseSession:
    global _rembg_session
    if _rembg_session is None:
        with _session_lock:
            if _rembg_session is None:
                from rembg import new_session

                _rembg_session = new_session(_REMBG_MODEL)
    return _rembg_session


def remove_background_if_requested(
    input_path: Path,
    output_path: Path,
    remove_background: bool,
) -> tuple[Path, str | None]:
    """
    Optionally remove background using rembg (lazy-imported to keep API startup fast).
    Never modifies the original image. Returns (resulting_path, warning_or_none).
    """
    if not remove_background:
        return input_path, None

    if output_path.suffix.lower() != ".png":
        raise ValueError("Background removal output must use a .png file extension.")
    if input_path.resolve() == output_path.resolve():
        raise ValueError("Background removal must not overwrite the source image.")

    if not is_rembg_available():
        message = (
            "Background removal was requested, but rembg or onnxruntime is unavailable. "
            "Install backend/requirements.txt or disable background removal."
        )
        logger.error(message)
        raise RuntimeError(message)

    from rembg import remove as rembg_remove

    with Image.open(input_path) as img:
        rgba = ImageOps.exif_transpose(img).convert("RGBA")
        try:
            # rembg downloads the u2net weights lazily. Network, proxy, or
            # certificate failures should not make the whole 3D pipeline fail.
            result = rembg_remove(rgba, session=_get_rembg_session())
        except Exception as exc:
            warning = (
                "Background removal was skipped because the rembg model could not be "
                f"loaded ({type(exc).__name__}). Continuing with the preprocessed image."
            )
            logger.warning("%s: %s", warning, exc)
            return input_path, warning

        if not isinstance(result, Image.Image):
            raise TypeError(
                f"rembg returned {type(result).__name__}; expected a PIL image."
            )
        result = result.convert("RGBA")
        if result.size != rgba.size:
            raise RuntimeError(
                f"rembg changed image dimensions from {rgba.size} to {result.size}."
            )
        if result.getchannel("A").getextrema()[0] == 255:
            raise RuntimeError(
                "rembg produced no transparent pixels; the background was not removed."
            )

        output_path.parent.mkdir(parents=True, exist_ok=True)
        result.save(output_path, format="PNG")

    return output_path, None
