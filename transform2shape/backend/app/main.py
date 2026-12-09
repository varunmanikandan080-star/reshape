from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.api.routes import auth, export, generation, health, models, upload
from app.config import settings
from app.core.errors import register_exception_handlers
from app.core.logging import logger
from app.db.database import init_db

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings.ensure_directories()
    init_db()
    logger.info("Transform2Shape API started (env=%s)", settings.APP_ENV)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
    description="AI-Powered Image to 3D Model Generation Platform API",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(upload.router)
app.include_router(generation.router)
app.include_router(models.router)
app.include_router(export.router)


@app.get("/{frontend_path:path}", include_in_schema=False)
def serve_frontend(frontend_path: str):
    index_path = FRONTEND_DIST / "index.html"
    if not index_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Frontend build not found. Run `npm run build` in the frontend directory.",
        )
    if frontend_path == "api" or frontend_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="API route not found.")

    frontend_root = FRONTEND_DIST.resolve()
    requested_path = (frontend_root / frontend_path).resolve()
    if frontend_root not in requested_path.parents and requested_path != frontend_root:
        raise HTTPException(status_code=404, detail="Frontend file not found.")
    if requested_path.is_file():
        return FileResponse(requested_path)
    return FileResponse(index_path)
