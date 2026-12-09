
from __future__ import annotations

import importlib
import importlib.util
import os
import platform
import sys
import threading
from contextlib import nullcontext
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps

from app.config import settings

_REQUIRED_MODULES = (
    "torch",
    "torchvision",
    "numpy",
    "einops",
    "jaxtyping",
    "omegaconf",
    "transformers",
    "trimesh",
    "safetensors",
    "huggingface_hub",
    "rembg",
    "texture_baker",
    "uv_unwrapper",
)
_MODEL_ID = "stabilityai/stable-fast-3d"
_FOREGROUND_RATIO = 0.85
_TEXTURE_RESOLUTION = 1024


class SF3DService:
    """Isolated inference wrapper for the official Stable Fast 3D implementation."""

    def __init__(self) -> None:
        self._model: Any | None = None
        self._active_device: str | None = None
        self._rembg_session: Any | None = None
        self._inference_lock = threading.Lock()

    @staticmethod
    def _repository_path() -> Path:
        default_path = Path(__file__).resolve().parents[2] / "third_party" / "SF3D"
        configured_path = os.environ.get("SF3D_REPO_PATH")
        return Path(configured_path).expanduser().resolve() if configured_path else default_path

    def _ensure_repository_on_path(self) -> Path:
        repository_path = self._repository_path()
        if not (repository_path / "sf3d" / "system.py").is_file():
            raise RuntimeError(
                "The official Stable Fast 3D source is missing. Clone "
                "Stability-AI/stable-fast-3d into backend/third_party/SF3D "
                "or set SF3D_REPO_PATH."
            )
        repository_string = str(repository_path)
        if repository_string not in sys.path:
            sys.path.insert(0, repository_string)
        return repository_path

    def check_availability(self) -> tuple[bool, str]:
        repository_path = self._repository_path()
        if not (repository_path / "sf3d" / "system.py").is_file():
            return (
                False,
                f"Official Stable Fast 3D source was not found at '{repository_path}'.",
            )

        repository_string = str(repository_path)
        if repository_string not in sys.path:
            sys.path.insert(0, repository_string)

        missing_modules = [
            module
            for module in _REQUIRED_MODULES
            if (spec := importlib.util.find_spec(module)) is None or spec.origin is None
        ]
        if missing_modules:
            return (
                False,
                "Stable Fast 3D dependencies are missing: "
                + ", ".join(missing_modules)
                + ". Install the official SF3D requirements, including its local "
                "texture_baker package.",
            )

        message = (
            "Stable Fast 3D source and dependencies are available. Model weights "
            "require Hugging Face access to stabilityai/stable-fast-3d."
        )
        if platform.system() == "Windows":
            message += " Upstream Windows support is experimental."
        return True, message

    def _load_model(self) -> tuple[Any, str]:
        self._ensure_repository_on_path()

        import torch

        force_cpu = (
            settings.DEVICE.lower() != "cuda"
            or os.environ.get("SF3D_USE_CPU", "0") == "1"
        )
        device = "cuda" if torch.cuda.is_available() and not force_cpu else "cpu"
        if self._model is None or self._active_device != device:
            try:
                sf3d_system = importlib.import_module("sf3d.system")
                model = sf3d_system.SF3D.from_pretrained(
                    os.environ.get("SF3D_MODEL_ID", _MODEL_ID),
                    config_name="config.yaml",
                    weight_name="model.safetensors",
                )
                model.to(device)
                model.eval()
            except Exception as exc:
                if "401" in str(exc) or "gated" in str(exc).lower():
                    raise RuntimeError(
                        "Could not load Stable Fast 3D weights. Request access to "
                        "stabilityai/stable-fast-3d on Hugging Face and authenticate "
                        "with a read token."
                    ) from exc
                raise RuntimeError(f"Could not load Stable Fast 3D: {exc}") from exc

            self._model = model
            self._active_device = device

        return self._model, device

    def _prepare_image(self, image_path: Path) -> Image.Image:
        self._ensure_repository_on_path()
        with Image.open(image_path) as source:
            image = ImageOps.exif_transpose(source).convert("RGBA")

        alpha = image.getchannel("A")
        if alpha.getextrema() == (255, 255):
            try:
                rembg = importlib.import_module("rembg")
                if self._rembg_session is None:
                    self._rembg_session = rembg.new_session("u2net")
                sf3d_utils = importlib.import_module("sf3d.utils")
                image = sf3d_utils.remove_background(
                    image, rembg_session=self._rembg_session
                )
            except Exception as exc:
                raise RuntimeError(
                    f"Stable Fast 3D foreground extraction failed: {exc}"
                ) from exc

        if not isinstance(image, Image.Image):
            raise TypeError("Stable Fast 3D preprocessing did not return a PIL image.")
        image = image.convert("RGBA")
        foreground = image.getchannel("A").point(
            lambda value: 255 if value > 127 else 0
        )
        if foreground.getbbox() is None:
            raise ValueError("The input image has no visible foreground for SF3D.")

        try:
            sf3d_utils = importlib.import_module("sf3d.utils")
            prepared = sf3d_utils.resize_foreground(image, _FOREGROUND_RATIO)
        except Exception as exc:
            raise RuntimeError(
                f"Stable Fast 3D foreground resizing failed: {exc}"
            ) from exc

        if not isinstance(prepared, Image.Image) or prepared.mode != "RGBA":
            raise RuntimeError(
                "Stable Fast 3D preprocessing must produce an RGBA PIL image."
            )
        return prepared

    def reconstruct(self, processed_image_path: Path, raw_output_path: Path) -> Path:
        """Create a textured GLB from one image using the official SF3D model."""
        processed_image_path = Path(processed_image_path)
        raw_output_path = Path(raw_output_path)
        if raw_output_path.suffix.lower() != ".glb":
            raise ValueError("Stable Fast 3D output must use a .glb file extension.")
        if processed_image_path.resolve() == raw_output_path.resolve():
            raise ValueError("Stable Fast 3D must not overwrite its input image.")
        if not processed_image_path.is_file():
            raise FileNotFoundError(
                f"Stable Fast 3D input image does not exist: {processed_image_path}"
            )

        with self._inference_lock:
            image = self._prepare_image(processed_image_path)
            model, device = self._load_model()
            temporary_output = raw_output_path.with_name(
                f"{raw_output_path.stem}.tmp.glb"
            )
            try:
                import torch

                autocast = (
                    torch.autocast(device_type="cuda", dtype=torch.bfloat16)
                    if device == "cuda"
                    else nullcontext()
                )
                with torch.inference_mode(), autocast:
                    mesh, _ = model.run_image(
                        image,
                        bake_resolution=_TEXTURE_RESOLUTION,
                        remesh="none",
                        vertex_count=-1,
                    )

                if mesh is None or isinstance(mesh, list):
                    raise RuntimeError(
                        "Stable Fast 3D returned no single-image mesh."
                    )

                raw_output_path.parent.mkdir(parents=True, exist_ok=True)
                mesh.export(str(temporary_output), include_normals=True)
                if not temporary_output.is_file() or temporary_output.stat().st_size == 0:
                    raise RuntimeError("Stable Fast 3D produced an empty GLB file.")
                temporary_output.replace(raw_output_path)
            except Exception as exc:
                if temporary_output.exists():
                    temporary_output.unlink()
                if isinstance(exc, RuntimeError) and str(exc).startswith(
                    "Stable Fast 3D"
                ):
                    raise
                if "out of memory" in str(exc).lower():
                    raise RuntimeError(
                        "Stable Fast 3D ran out of GPU memory. Close other GPU "
                        "applications or set SF3D_USE_CPU=1."
                    ) from exc
                raise RuntimeError(f"Stable Fast 3D inference failed: {exc}") from exc

            return raw_output_path


sf3d_service = SF3DService()


sf3d_service = SF3DService()
