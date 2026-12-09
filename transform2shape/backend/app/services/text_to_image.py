from __future__ import annotations

import importlib.util
import threading
from pathlib import Path

from app.config import settings
from app.core.errors import InferenceUnavailableError
from app.core.logging import logger

DEFAULT_TEXT_TO_IMAGE_MODEL = "stabilityai/sd-turbo"


class TextToImageService:
    """Generates a clean studio-lit reference image from a text prompt for Text-to-3D."""

    def __init__(self) -> None:
        self._pipeline = None
        self._active_device: str | None = None
        self._lock = threading.Lock()

    def check_availability(self) -> tuple[bool, str]:
        missing = [
            mod for mod in ("torch", "diffusers", "transformers")
            if importlib.util.find_spec(mod) is None
        ]
        if missing:
            return (
                False,
                "Text-to-3D requires "
                + ", ".join(missing)
                + ". Install diffusers to enable prompt-based 3D generation.",
            )
        return (
            True,
            f"Text-to-3D ready via {DEFAULT_TEXT_TO_IMAGE_MODEL} -> 3D reconstruction.",
        )

    def _load_pipeline(self):
        ok, msg = self.check_availability()
        if not ok:
            raise InferenceUnavailableError(msg)

        import torch
        from diffusers import AutoPipelineForText2Image

        device = "cuda" if settings.DEVICE.lower() == "cuda" and torch.cuda.is_available() else "cpu"
        if self._pipeline is None or self._active_device != device:
            dtype = torch.float16 if device == "cuda" else torch.float32
            logger.info("Loading Text-to-Image model '%s' on %s...", DEFAULT_TEXT_TO_IMAGE_MODEL, device)
            pipe = AutoPipelineForText2Image.from_pretrained(
                DEFAULT_TEXT_TO_IMAGE_MODEL,
                torch_dtype=dtype,
                variant="fp16" if device == "cuda" else None,
            )
            pipe.to(device)
            self._pipeline = pipe
            self._active_device = device
        return self._pipeline

    def generate_reference_image(self, prompt: str, output_path: Path) -> Path:
        """Render a centered, isolated object image from a text prompt."""
        clean_prompt = prompt.strip()
        if not clean_prompt:
            raise ValueError("Text prompt must not be empty.")

        studio_prompt = (
            f"studio product photo of {clean_prompt}, single centered object, "
            "clean solid white background, soft even lighting, sharp focus"
        )
        with self._lock:
            pipe = self._load_pipeline()
            result = pipe(
                prompt=studio_prompt,
                num_inference_steps=4,
                guidance_scale=0.0,
                width=512,
                height=512,
            )
            image = result.images[0]
            output_path.parent.mkdir(parents=True, exist_ok=True)
            image.save(output_path, format="PNG")

        # Release GPU memory before TripoSR/SF3D starts, especially on 6 GB GPUs.
        self._pipeline = None
        self._active_device = None
        try:
            import torch

            if settings.DEVICE.lower() == "cuda" and torch.cuda.is_available():
                torch.cuda.empty_cache()
        except Exception:
            pass
        return output_path


text_to_image_service = TextToImageService()
