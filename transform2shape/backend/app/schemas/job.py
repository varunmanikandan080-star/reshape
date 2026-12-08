from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field


class UploadImageResponse(BaseModel):
    image_id: str
    filename: str
    mime_type: str
    file_size: int
    width: int
    height: int
    warnings: list[str] = Field(default_factory=list)
    preview_url: str


class UploadImagesResponse(BaseModel):
    images: list[UploadImageResponse]
    count: int


class GenerateRequest(BaseModel):
    image_id: Optional[str] = None
    image_ids: Optional[list[str]] = None
    text_prompt: Optional[str] = None
    model_name: Optional[str] = None
    remove_background: bool = True
    quality_preset: Literal["draft", "standard", "high"] = "standard"
    demo_mode: bool = False
    demo_sample_id: Optional[str] = None


class GenerateResponse(BaseModel):
    job_id: str
    status: str
    current_stage: str
    is_demo: bool


class JobStatusResponse(BaseModel):
    job_id: str
    status: Literal[
        "QUEUED",
        "PREPROCESSING",
        "GENERATING",
        "POSTPROCESSING",
        "COMPLETED",
        "FAILED",
    ]
    current_stage: str
    is_demo: bool
    model_id: Optional[str] = None
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime
