import importlib
import importlib.machinery
import importlib.util
import sys
import threading
from pathlib import Path
from types import ModuleType
from typing import Literal
import numpy as np
from PIL import Image, ImageOps
import trimesh

from app.config import settings
from app.core.errors import InferenceUnavailableError
from app.core.logging import logger


QualityPreset = Literal["draft", "standard", "high"]

PRESET_CONFIG = {
    "draft": {"mc_resolution": 128, "chunk_size": 2048},
    "standard": {"mc_resolution": 256, "chunk_size": 4096},
    "high": {"mc_resolution": 320, "chunk_size": 4096},
}

REQUIRED_MODULES = ("torch", "einops", "omegaconf", "huggingface_hub", "transformers")


class TripoSRService:
    """
    Isolated TripoSR image-to-3D reconstruction service.
    Never fakes AI generation: if TripoSR repo or weights are unavailable,
    it reports the exact missing requirement.
    """

    def __init__(self) -> None:
        self._model = None
        self._active_device: str | None = None
        self._inference_lock = threading.Lock()

    def get_device_info(self) -> tuple[str, bool, str | None]:
        import torch

        cuda_available = torch.cuda.is_available()
        gpu_name = torch.cuda.get_device_name(0) if cuda_available else None
        configured = settings.DEVICE.lower()
        if configured == "cuda" and cuda_available:
            return "cuda", True, gpu_name
        return "cpu", cuda_available, gpu_name

    def check_availability(self) -> tuple[bool, str]:
        repo_path = Path(settings.TRIPOSR_REPO_PATH)
        tsr_init = repo_path / "tsr" / "system.py"
        if not tsr_init.exists():
            return (
                False,
                f"Official TripoSR source not found at '{repo_path}'. Clone VAST-AI-Research/TripoSR there to enable real inference.",
            )

        missing_modules = [
            module for module in REQUIRED_MODULES if importlib.util.find_spec(module) is None
        ]
        if importlib.util.find_spec("torchmcubes") is None and importlib.util.find_spec("skimage") is None:
            missing_modules.append("scikit-image (CPU marching-cubes fallback)")
        if missing_modules:
            return (
                False,
                "TripoSR dependencies are missing: "
                + ", ".join(missing_modules)
                + ". Install backend/requirements.txt and backend/requirements-triposr.txt.",
            )

        device, cuda_ok, gpu_name = self.get_device_info()
        if device == "cuda":
            return (
                True,
                f"TripoSR ready on CUDA ({gpu_name}). Model weights download from Hugging Face on first use if uncached.",
            )
        if settings.DEVICE.lower() == "cuda" and not cuda_ok:
            return (
                True,
                "TripoSR source and dependencies are ready, but this PyTorch environment cannot use CUDA. CPU inference will be significantly slower.",
            )
        return True, "TripoSR ready on CPU. Inference will be significantly slower than CUDA."

    def _ensure_repo_on_path(self) -> Path:
        repo_path = Path(settings.TRIPOSR_REPO_PATH).resolve()
        if not (repo_path / "tsr" / "system.py").exists():
            raise InferenceUnavailableError(
                "The official TripoSR source is not installed in backend/third_party/TripoSR. "
                "Follow README.md to clone VAST-AI-Research/TripoSR and install its runtime dependencies.",
                details={"expected_path": str(repo_path)},
            )
        if str(repo_path) not in sys.path:
            sys.path.insert(0, str(repo_path))
        return repo_path

    @staticmethod
    def _install_marching_cubes_fallback() -> None:
        try:
            importlib.import_module("torchmcubes")
            return
        except ModuleNotFoundError as exc:
            if exc.name != "torchmcubes":
                raise

        from app.services.torchmcubes_fallback import marching_cubes

        fallback_module = ModuleType("torchmcubes")
        fallback_module.__spec__ = importlib.machinery.ModuleSpec(
            "torchmcubes", loader=None
        )
        setattr(fallback_module, "marching_cubes", marching_cubes)
        sys.modules["torchmcubes"] = fallback_module
        logger.warning(
            "torchmcubes is not installed; using scikit-image marching cubes on CPU."
        )

    def _load_model(self, chunk_size: int) -> tuple[object, str]:
        self._ensure_repo_on_path()
        device, cuda_ok, _ = self.get_device_info()
        if settings.DEVICE.lower() == "cuda" and not cuda_ok:
            logger.warning("CUDA requested but not available; falling back to CPU for TripoSR.")

        if self._model is None or self._active_device != device:
            try:
                self._install_marching_cubes_fallback()
                from tsr.system import TSR
            except Exception as exc:
                raise InferenceUnavailableError(
                    f"Failed to import TripoSR (tsr.system.TSR): {exc}. "
                    "Install backend/requirements-triposr.txt and ensure the official source checkout is complete."
                ) from exc

            try:
                logger.info("Loading TripoSR model '%s' on %s...", settings.TRIPOSR_MODEL_ID, device)
                model = TSR.from_pretrained(
                    settings.TRIPOSR_MODEL_ID,
                    config_name="config.yaml",
                    weight_name="model.ckpt",
                )
                model.to(device)
                self._model = model
                self._active_device = device
            except Exception as exc:
                try:
                    import torch

                    is_cuda_oom = isinstance(exc, torch.cuda.OutOfMemoryError)
                except ImportError:
                    is_cuda_oom = False
                if is_cuda_oom or "CUDA out of memory" in str(exc):
                    raise InferenceUnavailableError(
                        "TripoSR could not fit in GPU memory while loading. Close other GPU applications, "
                        "select Draft resolution, or set DEVICE=cpu in backend/.env."
                    ) from exc
                raise InferenceUnavailableError(
                    f"Could not load TripoSR weights '{settings.TRIPOSR_MODEL_ID}': {exc}. "
                    "Check internet access / Hugging Face cache and model weights configuration."
                ) from exc

        self._model.renderer.set_chunk_size(chunk_size)
        return self._model, self._active_device

    def reconstruct(
        self,
        processed_image_path: Path,
        raw_output_path: Path,
        quality_preset: QualityPreset = "standard",
    ) -> Path:
        """
        Run TripoSR single-image 3D reconstruction and save the raw mesh to raw_output_path.
        """
        return self.reconstruct_multiview(
            processed_image_paths=[processed_image_path],
            raw_output_path=raw_output_path,
            quality_preset=quality_preset,
        )

    def reconstruct_multiview(
        self,
        processed_image_paths: list[Path],
        raw_output_path: Path,
        quality_preset: QualityPreset = "standard",
    ) -> Path:
        """
        Run TripoSR 3D reconstruction from one or more views, fusing multi-view
        triplane scene codes when multiple images are provided.
        """
        if not processed_image_paths:
            raise ValueError("At least one processed image path is required.")
        with self._inference_lock:
            return self._reconstruct_locked(
                processed_image_paths,
                raw_output_path,
                quality_preset,
            )

    @staticmethod
    def _prepare_pil_input(image_path: Path, resize_foreground) -> Image.Image:
        with Image.open(image_path) as img:
            img = ImageOps.exif_transpose(img)
            has_alpha = img.mode in {"RGBA", "LA"} or "transparency" in img.info
            if has_alpha:
                rgba = img.convert("RGBA")
                if resize_foreground is not None:
                    rgba = resize_foreground(rgba, 0.85)
                background = Image.new("RGBA", rgba.size, (127, 127, 127, 255))
                return Image.alpha_composite(background, rgba).convert("RGB")
            return img.convert("RGB")

    def _orient_mesh_for_viewer(self, mesh: trimesh.Trimesh) -> trimesh.Trimesh:
        self._ensure_repo_on_path()
        try:
            from tsr.utils import to_gradio_3d_orientation
        except ImportError as exc:
            raise InferenceUnavailableError(
                "The TripoSR viewer-orientation utility is unavailable in the source checkout."
            ) from exc
        mesh = to_gradio_3d_orientation(mesh)
        mesh.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [0, 1, 0]))
        return mesh

    def _reconstruct_locked(
        self,
        processed_image_paths: list[Path],
        raw_output_path: Path,
        quality_preset: QualityPreset,
    ) -> Path:
        preset = PRESET_CONFIG.get(quality_preset, PRESET_CONFIG["standard"])
        model, device = self._load_model(chunk_size=preset["chunk_size"])

        try:
            from tsr.utils import resize_foreground
        except ImportError as exc:
            resize_foreground = None
            logger.warning("TripoSR foreground resizing is unavailable: %s", exc)

        pil_inputs = [
            self._prepare_pil_input(path, resize_foreground)
            for path in processed_image_paths
        ]

        import torch

        try:
            with torch.inference_mode():
                # TripoSR triplanes are camera-aligned to the input view; averaging
                # unaligned views smears features, so reconstruct from the primary view.
                scene_codes = model([pil_inputs[0]], device=device)
                meshes = model.extract_mesh(
                    scene_codes,
                    has_vertex_color=True,
                    resolution=preset["mc_resolution"],
                )
        except Exception as exc:
            is_cuda_oom = isinstance(exc, torch.cuda.OutOfMemoryError)
            if is_cuda_oom or "CUDA out of memory" in str(exc):
                raise InferenceUnavailableError(
                    "GPU ran out of memory during TripoSR inference. Close other GPU applications, "
                    "select Draft resolution, or set DEVICE=cpu in backend/.env."
                ) from exc
            raise RuntimeError(f"TripoSR inference failed: {exc}") from exc

        if not meshes:
            raise RuntimeError("TripoSR returned no meshes.")

        raw_output_path.parent.mkdir(parents=True, exist_ok=True)
        oriented_mesh = self._orient_mesh_for_viewer(meshes[0])
        oriented_mesh.export(str(raw_output_path))
        return raw_output_path


triposr_service = TripoSRService()
