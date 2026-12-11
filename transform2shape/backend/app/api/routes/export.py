from pathlib import Path
from typing import Literal, Optional
from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import settings
from app.api.routes.auth import AuthenticatedUser, get_current_user
from app.core.errors import NotFoundError
from app.db.database import get_db
from app.db.models import GeneratedModel
from app.services.export_service import export_model_file
from app.services.printer_service import send_stl_to_printer
from app.services.supabase_storage import download_model_file

router = APIRouter(tags=["export"])


class SendToPrinterRequest(BaseModel):
    printer_url: str
    backend: Literal["octoprint", "moonraker"] = "octoprint"
    api_key: Optional[str] = None
    scale_mm: float = 100.0


@router.get("/api/export/{model_id}/{fmt}")
def export_model(
    model_id: str,
    fmt: str,
    scale_mm: float | None = Query(default=None, gt=0, le=5000),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    m = (
        db.query(GeneratedModel)
        .filter(
            GeneratedModel.id == model_id,
            GeneratedModel.owner_id == current_user.id,
        )
        .first()
    )
    if not m:
        raise NotFoundError(f"Model '{model_id}' not found.")

    source_glb = settings.OUTPUTS_DIR / m.id / "model.glb"
    source_glb.parent.mkdir(parents=True, exist_ok=True)
    source_glb.write_bytes(download_model_file(m.model_file_path))
    export_dir = settings.OUTPUTS_DIR / m.id / "exports"

    export_path, media_type, download_filename = export_model_file(
        source_glb_path=source_glb,
        export_dir=export_dir,
        model_id=m.id,
        model_name=m.model_name,
        fmt=fmt,
        scale_mm=scale_mm,
    )

    return FileResponse(
        path=export_path,
        media_type=media_type,
        filename=download_filename,
    )


@router.post("/api/export/{model_id}/send-to-printer")
def send_model_to_printer(
    model_id: str,
    payload: SendToPrinterRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    m = (
        db.query(GeneratedModel)
        .filter(
            GeneratedModel.id == model_id,
            GeneratedModel.owner_id == current_user.id,
        )
        .first()
    )
    if not m:
        raise NotFoundError(f"Model '{model_id}' not found.")

    source_glb = settings.OUTPUTS_DIR / m.id / "model.glb"
    source_glb.parent.mkdir(parents=True, exist_ok=True)
    source_glb.write_bytes(download_model_file(m.model_file_path))
    export_dir = settings.OUTPUTS_DIR / m.id / "exports"
    stl_path, _, _ = export_model_file(
        source_glb_path=source_glb,
        export_dir=export_dir,
        model_id=m.id,
        model_name=m.model_name,
        fmt="stl",
        scale_mm=payload.scale_mm,
    )
    return send_stl_to_printer(
        stl_path=stl_path,
        printer_url=payload.printer_url,
        backend=payload.backend,
        api_key=payload.api_key,
    )
