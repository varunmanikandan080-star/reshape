# Transform2Shape

**From Pixels to Possibilities.**

Transform2Shape is an AI-powered image-to-3D model generation platform MVP. It combines a commercial-grade React + Three.js product landing page, an interactive 3D Studio workspace, SQLite generation history, and a FastAPI backend integrating **TripoSR**, **OpenCV**, **rembg**, and **Trimesh**.

---

## Architecture Overview

- **`frontend/`**: React 18, TypeScript, Vite, Tailwind CSS, Three.js, React Three Fiber, Drei, Framer Motion, Lucide React
- **`backend/`**: Python, FastAPI, Pydantic v2, SQLAlchemy (SQLite), OpenCV, rembg, Trimesh, PyTorch, TripoSR service isolation
- **`docs/`**: Technical notes, TripoSR setup, and limitations documentation

### Core Workflow

```
UPLOAD IMAGE → PREPROCESS IMAGE (OpenCV + optional rembg) → AI RECONSTRUCTION (TripoSR) → MESH VALIDATION (Trimesh) → INTERACTIVE 3D PREVIEW → EXPORT (GLB / OBJ / STL)
```

---

## Quick Start

### 1. Backend Setup

```powershell
cd transform2shape/backend
copy .env.example .env
python -m pip install -r requirements.txt
```

Start the FastAPI server:

```powershell
uvicorn app.main:app --reload --port 8000
```

API documentation (Swagger UI) will be available at `http://localhost:8000/docs`.

### 2. Frontend Setup

```powershell
cd transform2shape/frontend
copy .env.example .env
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

---

## TripoSR AI Model Setup (Real AI Reconstruction)

TripoSR (`stabilityai/TripoSR`) is integrated in `backend/app/services/triposr_service.py`.

To enable real AI inference:

1. Clone the official TripoSR repository into `backend/third_party/TripoSR`:
   ```powershell
   git clone https://github.com/VAST-AI-Research/TripoSR.git backend/third_party/TripoSR
   ```
2. Install TripoSR's additional dependencies (e.g., `torchmcubes`, `transformers`, `omegaconf`, `einops`):
   ```powershell
   python -m pip install -r backend/third_party/TripoSR/requirements.txt
   ```
3. On first inference, TripoSR automatically downloads weights from Hugging Face (`stabilityai/TripoSR`). Ensure you have internet access or pre-cache the weights in your Hugging Face cache.
4. **Licensing**: Verify the upstream TripoSR code and model weights license (`MIT` for code / Stability AI / TripoSR terms) before commercial deployment.

### GPU & CPU Configuration

Set `DEVICE` in `backend/.env`:
- `DEVICE=cuda` (recommended): Uses NVIDIA CUDA GPU when available (6+ GB VRAM recommended for `standard`/`high` presets).
- `DEVICE=cpu`: Automatically used as a fallback if CUDA is unavailable, with a clear performance warning in `/api/capabilities` and the Studio UI.

---

## Demo Mode (Testing Without TripoSR Weights)

If TripoSR source/weights are not installed or your machine lacks sufficient VRAM, Transform2Shape provides a clearly labelled **Demo Mode** (`DEMO_MODE_FALLBACK=true` in `backend/.env`).

- Demo Mode generates real, procedural `.glb` meshes via Trimesh (`sculptural_vessel`, `minimalist_stool`, `torus_knot`, `mechanical_gear`) and runs them through the exact same mesh validation, SQLite persistence, Three.js viewer, and GLB/OBJ/STL export pipeline.
- Demo assets are always clearly badged as **`DEMO SAMPLE · NOT AI-GENERATED`** and are never presented as AI reconstruction results.

The `/login` page includes a demo-only sign-in:

- Email: `demo@transform2shape.ai`
- Password: `demo123`

The demo login stores a session flag in the current browser tab only; it is not connected to backend authentication and does not protect application routes.

The site root (`/`) opens the login page. After demo sign-in, visitors land on `/home`; the Home link in the navigation returns to the landing page.

---

## Running Tests

Backend tests (`pytest`):

```powershell
cd transform2shape/backend
python -m pytest -v
```

Frontend production build & typecheck:

```powershell
cd transform2shape/frontend
npm run build
```
