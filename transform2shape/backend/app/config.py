from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "Transform2Shape API"
    APP_ENV: str = "development"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    MAX_UPLOAD_MB: int = 10
    DEMO_MODE_FALLBACK: bool = False
    DEVICE: str = "cpu"

    RECONSTRUCTION_BACKEND: str = "auto"

    BLIP3D_REPO_PATH: str = str(BASE_DIR / "third_party" / "BLIP-3D")
    BLIP3D_SS_CHECKPOINT: str = ""
    BLIP3D_SHAPE_CHECKPOINT: str = ""
    BLIP3D_TEX_CHECKPOINT: str = ""
    BLIP3D_DEVICE: str = "cpu"

    TRIPOSR_MODEL_ID: str = "stabilityai/TripoSR"
    TRIPOSR_REPO_PATH: str = str(BASE_DIR / "third_party" / "TripoSR")
    SF3D_MODEL_ID: str = "stabilityai/stable-fast-3d"
    SF3D_REPO_PATH: str = str(BASE_DIR / "third_party" / "SF3D")

    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'transform2shape.db').as_posix()}"
    SUPABASE_URL: str = ""
    SUPABASE_PUBLISHABLE_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_STORAGE_BUCKET: str = "generated-models"

    STORAGE_DIR: Path = BASE_DIR / "storage"
    UPLOADS_DIR: Path = BASE_DIR / "storage" / "uploads"
    OUTPUTS_DIR: Path = BASE_DIR / "storage" / "outputs"
    DEMO_MODELS_DIR: Path = BASE_DIR / "storage" / "demo_models"

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_MB * 1024 * 1024

    def ensure_directories(self) -> None:
        self.STORAGE_DIR.mkdir(parents=True, exist_ok=True)
        self.UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
        self.OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
        self.DEMO_MODELS_DIR.mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.ensure_directories()
