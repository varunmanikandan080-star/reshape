import json
import uuid
from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.orm import Session

from app.api.routes.auth import AuthenticatedUser, get_current_user
from app.core.errors import NotFoundError, ValidationError
from app.core.job_manager import run_generation_job
from app.db.database import get_db
from app.db.models import GenerationJob, UploadedImage
from app.schemas.job import GenerateRequest, GenerateResponse, JobStatusResponse

router = APIRouter(tags=["generation"])


@router.post("/api/generate", response_model=GenerateResponse)
def start_generation(
    payload: GenerateRequest,
    background_tasks: BackgroundTasks,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.demo_mode:
        raise ValidationError("Demo Mode has been removed. Upload an image or provide a text prompt for AI 3D reconstruction.")

    clean_prompt = payload.text_prompt.strip() if payload.text_prompt else None
    requested_ids = [img_id for img_id in (payload.image_ids or []) if img_id]
    if payload.image_id and payload.image_id not in requested_ids:
        requested_ids.insert(0, payload.image_id)

    if not requested_ids and not clean_prompt:
        raise ValidationError("Provide at least one uploaded image_id/image_ids or a text_prompt.")

    if requested_ids:
        found = {
            row.id
            for row in db.query(UploadedImage.id)
            .filter(
                UploadedImage.id.in_(requested_ids),
                UploadedImage.owner_id == current_user.id,
            )
            .all()
        }
        missing = [img_id for img_id in requested_ids if img_id not in found]
        if missing:
            raise NotFoundError(f"Uploaded image(s) not found: {', '.join(missing)}.")

    job_id = uuid.uuid4().hex
    job = GenerationJob(
        id=job_id,
        owner_id=current_user.id,
        image_id=requested_ids[0] if requested_ids else None,
        image_ids=json.dumps(requested_ids) if requested_ids else None,
        text_prompt=clean_prompt,
        status="QUEUED",
        current_stage="Queued for Text-to-3D generation" if clean_prompt and not requested_ids else "Queued for processing",
        quality_preset=payload.quality_preset,
        remove_background=payload.remove_background,
        is_demo=False,
        demo_sample_id=None,
    )
    db.add(job)
    db.commit()

    background_tasks.add_task(run_generation_job, job_id)

    return GenerateResponse(
        job_id=job.id,
        status=job.status,
        current_stage=job.current_stage,
        is_demo=job.is_demo,
    )


@router.get("/api/status/{job_id}", response_model=JobStatusResponse)
def get_job_status(
    job_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = (
        db.query(GenerationJob)
        .filter(
            GenerationJob.id == job_id,
            GenerationJob.owner_id == current_user.id,
        )
        .first()
    )
    if not job:
        raise NotFoundError(f"Generation job '{job_id}' not found.")

    return JobStatusResponse(
        job_id=job.id,
        status=job.status,  # type: ignore[arg-type]
        current_stage=job.current_stage,
        is_demo=job.is_demo,
        model_id=job.model.id if job.model else None,
        error_message=job.error_message,
        created_at=job.created_at,
        updated_at=job.updated_at,
    )
