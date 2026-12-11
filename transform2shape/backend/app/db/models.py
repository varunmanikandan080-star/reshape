from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.db.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class UploadedImage(Base):
    __tablename__ = "uploaded_images"

    id = Column(String(64), primary_key=True, index=True)
    owner_id = Column(String(64), nullable=True, index=True)
    original_filename = Column(String(255), nullable=False)
    original_path = Column(String(512), nullable=False)
    processed_path = Column(String(512), nullable=True)
    mime_type = Column(String(64), nullable=False)
    file_size = Column(Integer, nullable=False)
    width = Column(Integer, nullable=False)
    height = Column(Integer, nullable=False)
    warnings = Column(Text, nullable=True)  # JSON list
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class GenerationJob(Base):
    __tablename__ = "generation_jobs"

    id = Column(String(64), primary_key=True, index=True)
    owner_id = Column(String(64), nullable=True, index=True)
    image_id = Column(String(64), ForeignKey("uploaded_images.id", ondelete="SET NULL"), nullable=True)
    image_ids = Column(Text, nullable=True)  # JSON list of image IDs for multi-view
    text_prompt = Column(Text, nullable=True)
    status = Column(String(32), nullable=False, default="QUEUED")
    current_stage = Column(String(128), nullable=False, default="Queued for processing")
    quality_preset = Column(String(32), nullable=False, default="standard")
    remove_background = Column(Boolean, nullable=False, default=True)
    is_demo = Column(Boolean, nullable=False, default=False)
    demo_sample_id = Column(String(64), nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    model = relationship("GeneratedModel", back_populates="job", uselist=False)


class GeneratedModel(Base):
    __tablename__ = "generated_models"

    id = Column(String(64), primary_key=True, index=True)
    owner_id = Column(String(64), nullable=True, index=True)
    job_id = Column(String(64), ForeignKey("generation_jobs.id", ondelete="CASCADE"), nullable=False, unique=True)
    model_name = Column(String(255), nullable=False)
    original_image_path = Column(String(512), nullable=True)
    processed_image_path = Column(String(512), nullable=True)
    model_file_path = Column(String(512), nullable=False)
    raw_model_file_path = Column(String(512), nullable=True)
    texture_available = Column(Boolean, nullable=False, default=False)
    polygon_count = Column(Integer, nullable=False, default=0)
    vertex_count = Column(Integer, nullable=False, default=0)
    file_size = Column(Integer, nullable=False, default=0)
    validation_status = Column(String(64), nullable=False, default="VALID")
    validation_details = Column(Text, nullable=True)  # JSON dict
    normalized_dimensions = Column(Text, nullable=False, default="{}")  # JSON dict
    is_demo = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    job = relationship("GenerationJob", back_populates="model")


class User(Base):
    __tablename__ = "users"

    id = Column(String(64), primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
