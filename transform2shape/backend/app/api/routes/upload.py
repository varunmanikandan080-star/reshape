import json
from pathlib import Path
from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.config import settings
from app.core.errors import NotFoundError
from app.db.database import get_db
from app.db.models import UploadedImage
from app.schemas.job import UploadImageResponse, UploadImagesResponse
from app.services.background_removal import remove_background_if_requested
from app.services.image_validation import validate_upload_file
from app.services.opencv_preprocess import preprocess_image_opencv

router = APIRouter(tags=["upload"])


async def _save_uploaded_image(file: UploadFile, db: Session) -> UploadImageResponse:
    """Validate, persist, and register one uploaded image."""
    file_bytes = await file.read()
    image_id, ext, width, height, warnings = validate_upload_file(
        filename=file.filename or "",
        content_type=file.content_type,
        file_bytes=file_bytes,
    )

    safe_filename = f"{image_id}{ext}"
    original_path = settings.UPLOADS_DIR / safe_filename
    original_path.write_bytes(file_bytes)

    record = UploadedImage(
        id=image_id,
        original_filename=Path(file.filename or safe_filename).name,
        original_path=str(original_path),
        mime_type=file.content_type or "image/png",
        file_size=len(file_bytes),
        width=width,
        height=height,
        warnings=json.dumps(warnings),
    )
    db.add(record)
    db.flush()

    return UploadImageResponse(
        image_id=image_id,
        filename=record.original_filename,
        mime_type=record.mime_type,
        file_size=record.file_size,
        width=width,
        height=height,
        warnings=warnings,
        preview_url=f"/api/uploads/{image_id}",
    )


@router.post("/api/upload", response_model=UploadImageResponse)
async def upload_image(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    response = await _save_uploaded_image(file, db)
    db.commit()
    return response


@router.post("/api/upload/multiple", response_model=UploadImagesResponse)
async def upload_images(
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
):
    """Upload multiple validated images in one multipart request.

    The returned image IDs can be passed together as ``image_ids`` to
    ``POST /api/generate`` for multi-view reconstruction.
    """
    if not files:
        raise ValueError("At least one image file is required.")

    responses = []
    try:
        for file in files:
            responses.append(await _save_uploaded_image(file, db))
        db.commit()
    except Exception:
        db.rollback()
        raise

    return UploadImagesResponse(images=responses, count=len(responses))


@router.get("/api/uploads/{image_id}")
def get_uploaded_image(image_id: str, db: Session = Depends(get_db)):
    record = db.query(UploadedImage).filter(UploadedImage.id == image_id).first()
    if not record:
        raise NotFoundError("Uploaded image not found.")
    path = Path(record.original_path).resolve()
    if not path.exists() or settings.UPLOADS_DIR.resolve() not in path.parents:
        raise NotFoundError("Image file not found on disk.")
    return FileResponse(path)


@router.post("/api/uploads/{image_id}/preview-preprocess")
def preview_preprocess(image_id: str, remove_background: bool = True, db: Session = Depends(get_db)):
    """
    Generate and return a before/after preprocessed image preview (e.g. rembg background removal)
    without modifying the original uploaded image.
    """
    record = db.query(UploadedImage).filter(UploadedImage.id == image_id).first()
    if not record:
        raise NotFoundError("Uploaded image not found.")
    original_path = Path(record.original_path)
    if not original_path.exists():
        raise NotFoundError("Original image file missing.")

    preprocessed_path = settings.UPLOADS_DIR / f"{image_id}_preprocessed.png"
    preprocess_image_opencv(original_path, preprocessed_path)

    final_path = preprocessed_path
    warning = None
    if remove_background:
        nobg_path = settings.UPLOADS_DIR / f"{image_id}_nobg.png"
        final_path, warning = remove_background_if_requested(preprocessed_path, nobg_path, True)

    record.processed_path = str(final_path)
    db.commit()

    return {
        "image_id": image_id,
        "processed_preview_url": f"/api/uploads/{image_id}/processed?v={int(final_path.stat().st_mtime)}",
        "warning": warning,
    }


@router.get("/api/uploads/{image_id}/processed")
def get_processed_image(image_id: str, db: Session = Depends(get_db)):
    record = db.query(UploadedImage).filter(UploadedImage.id == image_id).first()
    if not record or not record.processed_path:
        raise NotFoundError("Processed image preview not found.")
    path = Path(record.processed_path).resolve()
    if not path.exists() or settings.UPLOADS_DIR.resolve() not in path.parents:
        raise NotFoundError("Processed image file not found on disk.")
    return FileResponse(path)
