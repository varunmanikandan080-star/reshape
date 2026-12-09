from fastapi import APIRouter

from app.config import settings
from app.core.job_manager import select_reconstruction_backend
from app.schemas.model import SystemCapabilitiesResponse
from app.services.background_removal import is_rembg_available
from app.services.blip3d_service import blip3d_service
from app.services.export_service import SUPPORTED_EXPORT_FORMATS
from app.services.sf3d_service import sf3d_service
from app.services.text_to_image import text_to_image_service
from app.services.triposr_service import triposr_service

router = APIRouter(tags=["health"])


@router.get("/api/health")
def health_check():
    return {"status": "ok", "service": settings.APP_NAME, "env": settings.APP_ENV}


@router.get("/api/capabilities", response_model=SystemCapabilitiesResponse)
def get_capabilities():
    active_device, cuda_ok, gpu_name = triposr_service.get_device_info()
    triposr_ok, triposr_msg = triposr_service.check_availability()
    blip3d_ok, blip3d_msg = blip3d_service.check_availability()
    sf3d_ok, sf3d_msg = sf3d_service.check_availability()
    text_ok, text_msg = text_to_image_service.check_availability()
    active_backend = select_reconstruction_backend()
    return SystemCapabilitiesResponse(
        device_configured=settings.DEVICE,
        device_active=active_device,
        cuda_available=cuda_ok,
        gpu_name=gpu_name,
        triposr_available=triposr_ok,
        triposr_status_message=triposr_msg,
        blip3d_available=blip3d_ok,
        blip3d_status_message=blip3d_msg,
        sf3d_available=sf3d_ok,
        sf3d_status_message=sf3d_msg,
        active_reconstruction_backend=active_backend,
        text_to_3d_available=text_ok,
        text_to_3d_status_message=text_msg,
        multiview_available=True,
        rembg_available=is_rembg_available(),
        demo_mode_fallback=settings.DEMO_MODE_FALLBACK,
        supported_export_formats=list(SUPPORTED_EXPORT_FORMATS.keys()),
    )
