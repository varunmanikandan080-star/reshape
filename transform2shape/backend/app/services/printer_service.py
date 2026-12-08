from __future__ import annotations

from pathlib import Path
from typing import Literal
import httpx

from app.core.errors import ValidationError

PrinterBackend = Literal["octoprint", "moonraker"]


def send_stl_to_printer(
    stl_path: Path,
    printer_url: str,
    backend: PrinterBackend = "octoprint",
    api_key: str | None = None,
) -> dict:
    """Upload a prepared STL file directly to an OctoPrint or Moonraker 3D printer."""
    base_url = printer_url.strip().rstrip("/")
    if not base_url.startswith(("http://", "https://")):
        raise ValidationError("printer_url must start with http:// or https://")
    if not stl_path.is_file():
        raise FileNotFoundError(f"STL file not found: {stl_path}")

    headers: dict[str, str] = {}
    if backend == "octoprint":
        if api_key:
            headers["X-Api-Key"] = api_key.strip()
        endpoint = f"{base_url}/api/files/local"
    elif backend == "moonraker":
        if api_key:
            headers["X-Api-Key"] = api_key.strip()
        endpoint = f"{base_url}/server/files/upload"
    else:
        raise ValidationError(f"Unsupported printer backend '{backend}'.")

    with stl_path.open("rb") as f:
        files = {"file": (stl_path.name, f, "model/stl")}
        res = httpx.post(endpoint, headers=headers, files=files, timeout=30.0)
        res.raise_for_status()

    return {
        "sent": True,
        "backend": backend,
        "endpoint": endpoint,
        "filename": stl_path.name,
        "status_code": res.status_code,
    }
