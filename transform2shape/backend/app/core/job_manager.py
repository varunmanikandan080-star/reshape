import json
import time
import uuid
from pathlib import Path
from sqlalchemy.orm import Session

from app.config import settings
from app.core.errors import InferenceUnavailableError
from app.core.logging import logger
from app.db.database import SessionLocal
from app.db.models import GeneratedModel, GenerationJob, UploadedImage, utc_now
from app.services.background_removal import remove_background_if_requested
from app.services.blip3d_service import blip3d_service
from app.services.mesh_stats import process_and_validate_mesh
from app.services.opencv_preprocess import preprocess_image_opencv
from app.services.sf3d_service import sf3d_service
from app.services.image_relief import create_image_relief
from app.services.structured_shape_extraction import extract_colored_shapes
from app.services.text_to_image import text_to_image_service
from app.services.triposr_service import triposr_service
from app.services.supabase_storage import upload_model_file


def select_reconstruction_backend() -> str:
    """Prefer learned BLIP-3D when configured, then use the existing backends."""
    configured = settings.RECONSTRUCTION_BACKEND.strip().lower()
    if configured == "blip3d":
        return "blip3d"
    if configured == "sf3d":
        return "sf3d"
    if configured == "triposr":
        return "triposr"
    if configured == "auto":
        blip_ok, _ = blip3d_service.check_availability()
        if blip_ok:
            return "blip3d"
        sf3d_ok, _ = sf3d_service.check_availability()
        return "sf3d" if sf3d_ok else "triposr"
    raise ValueError(
        f"Unsupported RECONSTRUCTION_BACKEND '{settings.RECONSTRUCTION_BACKEND}'. "
        "Expected 'auto', 'blip3d', 'sf3d', or 'triposr'."
    )


def _update_job(db: Session, job: GenerationJob, status: str, stage: str, error: str | None = None) -> None:
    job.status = status
    job.current_stage = stage
    job.error_message = error
    job.updated_at = utc_now()
    db.commit()


def run_generation_job(job_id: str) -> None:
    """
    Execute the image-to-3D pipeline asynchronously in a background worker.
    Replaceable with Celery/Redis in production.
    """
    db = SessionLocal()
    try:
        job = db.query(GenerationJob).filter(GenerationJob.id == job_id).first()
        if not job:
            logger.error("Job %s not found in worker.", job_id)
            return

        existing_model = db.query(GeneratedModel).filter(GeneratedModel.job_id == job_id).first()
        if existing_model:
            _update_job(db, job, "COMPLETED", "3D model is ready", error=None)
            logger.info("Generation job %s already has a model; skipping duplicate execution.", job_id)
            return

        model_id = uuid.uuid4().hex
        output_dir = settings.OUTPUTS_DIR / model_id
        output_dir.mkdir(parents=True, exist_ok=True)
        processed_glb_path = output_dir / "model.glb"

        if job.is_demo:
            raise ValueError("Demo Mode has been removed.")

        # Real AI Reconstruction Pipeline (Text-to-3D, Single-Image, or Multi-Image)
        image_id_list: list[str] = []
        if job.image_ids:
            image_id_list = [i for i in json.loads(job.image_ids) if i]
        elif job.image_id:
            image_id_list = [job.image_id]

        processed_paths: list[Path] = []
        primary_original_path: Path | None = None
        base_name = f"Model_{model_id[:6]}"

        if image_id_list:
            img_records = [
                db.query(UploadedImage).filter(UploadedImage.id == img_id).first()
                for img_id in image_id_list
            ]
            for idx, (img_id, img_rec) in enumerate(zip(image_id_list, img_records)):
                if not img_rec:
                    raise ValueError(f"Uploaded image '{img_id}' not found.")
                original_path = Path(img_rec.original_path)
                if not original_path.exists():
                    raise ValueError(f"Original uploaded image file is missing for '{img_id}'.")
                if idx == 0:
                    primary_original_path = original_path
                    base_name = Path(img_rec.original_filename).stem or base_name

                _update_job(
                    db,
                    job,
                    "PREPROCESSING",
                    f"Preprocessing image {idx + 1}/{len(image_id_list)} with OpenCV",
                )
                preprocessed_path = settings.UPLOADS_DIR / f"{img_rec.id}_preprocessed.png"
                preprocess_image_opencv(original_path, preprocessed_path)

                final_input_path = preprocessed_path
                if job.remove_background:
                    _update_job(
                        db,
                        job,
                        "PREPROCESSING",
                        f"Removing background {idx + 1}/{len(image_id_list)} with rembg",
                    )
                    bg_removed_path = settings.UPLOADS_DIR / f"{img_rec.id}_nobg.png"
                    final_input_path, bg_warning = remove_background_if_requested(
                        preprocessed_path, bg_removed_path, remove_background=True
                    )
                    if bg_warning:
                        logger.warning(bg_warning)

                img_rec.processed_path = str(final_input_path)
                processed_paths.append(final_input_path)
            db.commit()
        elif job.text_prompt:
            _update_job(db, job, "PREPROCESSING", "Generating reference image from text prompt")
            prompt_raw_path = output_dir / "text_reference.png"
            text_to_image_service.generate_reference_image(job.text_prompt, prompt_raw_path)
            primary_original_path = prompt_raw_path
            safe_prompt_stem = "".join(
                c if c.isalnum() or c in "-_" else "_" for c in job.text_prompt[:32]
            ).strip("_")
            base_name = safe_prompt_stem or base_name

            _update_job(db, job, "PREPROCESSING", "Preprocessing generated image with OpenCV")
            preprocessed_path = output_dir / "text_preprocessed.png"
            preprocess_image_opencv(prompt_raw_path, preprocessed_path)

            final_input_path = preprocessed_path
            if job.remove_background:
                _update_job(db, job, "PREPROCESSING", "Removing background with rembg")
                bg_removed_path = output_dir / "text_nobg.png"
                final_input_path, bg_warning = remove_background_if_requested(
                    preprocessed_path, bg_removed_path, remove_background=True
                )
                if bg_warning:
                    logger.warning(bg_warning)
            processed_paths.append(final_input_path)
        else:
            raise ValueError("No image_id, image_ids, or text_prompt associated with generation job.")

        # Stage 2: GENERATING (learned reconstruction or single-image shape extraction)
        backend = select_reconstruction_backend()
        structured_shape_count = 0
        if len(processed_paths) == 1 and backend != "blip3d":
            _update_job(db, job, "GENERATING", "Detecting and extruding colored shapes")
            structured_path = output_dir / "raw_structured_shapes.glb"
            structured_shape_count = extract_colored_shapes(processed_paths[0], structured_path)

        used_image_fallback = False
        if structured_shape_count:
            raw_mesh_path = structured_path
        else:
            try:
                if backend == "blip3d":
                    _update_job(db, job, "GENERATING", f"Running BLIP-3D learned reconstruction ({len(processed_paths)} views)")
                    raw_mesh_path = output_dir / "raw_blip3d.glb"
                    blip3d_service.reconstruct(processed_paths, raw_mesh_path, output_dir)
                elif len(processed_paths) > 1:
                    _update_job(
                        db,
                        job,
                        "GENERATING",
                        f"Running TripoSR from the first uploaded view ({len(processed_paths)} images supplied)",
                    )
                    raw_mesh_path = output_dir / "raw_triposr_primary_view.glb"
                    triposr_service.reconstruct(
                        processed_image_path=processed_paths[0],
                        raw_output_path=raw_mesh_path,
                        quality_preset=job.quality_preset,  # type: ignore[arg-type]
                    )
                elif backend == "sf3d":
                    _update_job(db, job, "GENERATING", "Running Stable Fast 3D AI reconstruction")
                    raw_mesh_path = output_dir / "raw_sf3d.glb"
                    sf3d_service.reconstruct(
                        processed_image_path=processed_paths[0],
                        raw_output_path=raw_mesh_path,
                    )
                else:
                    _update_job(db, job, "GENERATING", "Running TripoSR AI 3D reconstruction")
                    raw_mesh_path = output_dir / "raw_triposr.glb"
                    triposr_service.reconstruct(
                        processed_image_path=processed_paths[0],
                        raw_output_path=raw_mesh_path,
                        quality_preset=job.quality_preset,  # type: ignore[arg-type]
                    )
            except InferenceUnavailableError as exc:
                raw_mesh_path = output_dir / "raw_image_relief.glb"
                create_image_relief(processed_paths[0], raw_mesh_path)
                used_image_fallback = True
                _update_job(
                    db,
                    job,
                    "GENERATING",
                    "AI weights unavailable; building a model from uploaded image pixels",
                )
                logger.warning("AI reconstruction unavailable; using image-derived relief: %s", exc)

        # Stage 3: POSTPROCESSING (Trimesh validation & normalization)
        _update_job(db, job, "POSTPROCESSING", "Validating and normalizing 3D mesh")
        analysis = process_and_validate_mesh(raw_mesh_path, processed_glb_path)
        if structured_shape_count:
            analysis.validation_details["source"] = "structured_shape_extraction"
            analysis.validation_details["extracted_shape_count"] = structured_shape_count
        elif used_image_fallback:
            analysis.validation_details["source"] = "image_derived_relief"
        elif len(processed_paths) > 1 and backend != "blip3d":
            analysis.validation_details["source"] = "triposr_primary_view"
            analysis.validation_details["input_view_count"] = len(processed_paths)
            analysis.validation_details["inference_view_count"] = 1

        storage_key = f"models/{job.owner_id}/{model_id}/model.glb"
        upload_model_file(analysis.processed_glb_path, storage_key)

        record = GeneratedModel(
            id=model_id,
            owner_id=job.owner_id,
            job_id=job.id,
            model_name=base_name,
            original_image_path=str(primary_original_path) if primary_original_path else None,
            processed_image_path=str(processed_paths[0]),
            model_file_path=storage_key,
            raw_model_file_path=str(raw_mesh_path),
            texture_available=analysis.texture_available,
            polygon_count=analysis.polygon_count,
            vertex_count=analysis.vertex_count,
            file_size=analysis.file_size,
            validation_status=analysis.validation_status,
            validation_details=json.dumps(analysis.validation_details),
            normalized_dimensions=json.dumps(analysis.normalized_dimensions),
            is_demo=False,
        )
        db.add(record)
        db.commit()
        _update_job(db, job, "COMPLETED", "3D model reconstruction complete")

    except Exception as exc:
        logger.exception("Generation job %s failed: %s", job_id, exc)
        job = db.query(GenerationJob).filter(GenerationJob.id == job_id).first()
        if job:
            _update_job(db, job, "FAILED", "Generation failed", error=str(exc))
    finally:
        db.close()
