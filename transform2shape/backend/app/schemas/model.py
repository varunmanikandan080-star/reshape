from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel


class NormalizedDimensions(BaseModel):
    x: float
    y: float
    z: float
    unit_label: str = "normalized"


class ModelMetadataResponse(BaseModel):
    id: str
    job_id: str
    model_name: str
    texture_available: bool
    polygon_count: int
    vertex_count: int
    file_size: int
    validation_status: str
    validation_details: dict[str, Any]
    normalized_dimensions: NormalizedDimensions
    is_demo: bool
    preview_url: str
    original_image_url: Optional[str] = None
    processed_image_url: Optional[str] = None
    created_at: datetime


class SystemCapabilitiesResponse(BaseModel):
    device_configured: str
    device_active: str
    cuda_available: bool
    gpu_name: Optional[str] = None
    triposr_available: bool
    triposr_status_message: str
    blip3d_available: bool = False
    blip3d_status_message: str = ""
    sf3d_available: bool = False
    sf3d_status_message: str = ""
    active_reconstruction_backend: str = "triposr"
    text_to_3d_available: bool = False
    text_to_3d_status_message: str = ""
    multiview_available: bool = True
    rembg_available: bool
    demo_mode_fallback: bool
    supported_export_formats: list[str]
