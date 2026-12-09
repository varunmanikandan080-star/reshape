from __future__ import annotations

import importlib.util
import shutil
import sys
from pathlib import Path
from threading import Lock

from app.config import settings
from app.core.errors import InferenceUnavailableError
from app.core.logging import logger


class BLIP3DService:
    """Optional adapter for Salesforce BLIP-3D's pretrained inference pipeline."""

    def __init__(self) -> None:
        self._pipeline = None
        self._lock = Lock()

    def check_availability(self) -> tuple[bool, str]:
        repo = Path(settings.BLIP3D_REPO_PATH)
        if not (repo / "blip3d" / "infer" / "pipeline.py").exists():
            return False, f"BLIP-3D source not found at '{repo}'."
        checkpoints = [
            settings.BLIP3D_SS_CHECKPOINT,
            settings.BLIP3D_SHAPE_CHECKPOINT,
            settings.BLIP3D_TEX_CHECKPOINT,
        ]
        if not all(checkpoints):
            return False, "Configure BLIP3D_SS_CHECKPOINT, BLIP3D_SHAPE_CHECKPOINT, and BLIP3D_TEX_CHECKPOINT."
        if not settings.BLIP3D_DEVICE.lower().startswith("cuda"):
            return False, "BLIP-3D requires CUDA and is unavailable in CPU-only mode."
        missing = [name for name in ("torch", "transformers", "trellis2", "o_voxel") if importlib.util.find_spec(name) is None]
        if missing:
            return False, "BLIP-3D runtime dependencies are missing: " + ", ".join(missing) + "."
        try:
            import torch

            if settings.BLIP3D_DEVICE.startswith("cuda") and not torch.cuda.is_available():
                return False, "BLIP-3D requires a CUDA GPU; this machine has no CUDA-enabled PyTorch runtime."
        except ImportError:
            return False, "PyTorch is not installed for BLIP-3D."
        return True, "BLIP-3D pretrained multi-image/PBR reconstruction is ready."

    def _load_pipeline(self):
        available, message = self.check_availability()
        if not available:
            raise InferenceUnavailableError(message)
        with self._lock:
            if self._pipeline is None:
                repo = str(Path(settings.BLIP3D_REPO_PATH).resolve())
                if repo not in sys.path:
                    sys.path.insert(0, repo)
                from blip3d.infer.pipeline import Pipeline

                self._pipeline = Pipeline.separate(
                    settings.BLIP3D_SS_CHECKPOINT,
                    settings.BLIP3D_SHAPE_CHECKPOINT,
                    settings.BLIP3D_TEX_CHECKPOINT,
                    device=settings.BLIP3D_DEVICE,
                )
        return self._pipeline

    @staticmethod
    def _prepare_inputs(image_paths: list[Path], work_dir: Path) -> list[str]:
        from PIL import Image

        prepared: list[str] = []
        for index, source in enumerate(image_paths):
            target = work_dir / f"blip3d_input_{index}.png"
            with Image.open(source) as image:
                image.convert("RGBA").save(target, format="PNG")
            prepared.append(str(target))
        return prepared

    def reconstruct(self, image_paths: list[Path], output_path: Path, work_dir: Path) -> Path:
        if not 1 <= len(image_paths) <= 4:
            raise InferenceUnavailableError("BLIP-3D accepts one to four images per reconstruction.")
        pipeline = self._load_pipeline()
        inputs = self._prepare_inputs(image_paths, work_dir)
        condition = pipeline.prep_render(inputs[0]) if len(inputs) == 1 else pipeline.prep_renders(inputs)
        latents = pipeline.generate(condition, seed=0)
        if latents.info.get("empty"):
            raise RuntimeError("BLIP-3D returned an empty sparse structure.")
        output_dir = output_path.parent / "blip3d_export"
        exported = pipeline.export(latents, str(output_dir))
        source = Path(exported["glb"])
        output_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, output_path)
        logger.info("BLIP-3D exported a learned reconstruction to %s", output_path)
        return output_path


blip3d_service = BLIP3DService()
