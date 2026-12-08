from pathlib import Path
import numpy as np
import trimesh

from app.core.errors import NotFoundError, ValidationError

SUPPORTED_EXPORT_FORMATS = {
    "glb": {"media_type": "model/gltf-binary", "extension": ".glb"},
    "obj": {"media_type": "text/plain", "extension": ".obj"},
    "stl": {"media_type": "model/stl", "extension": ".stl"},
}

DEFAULT_STL_SCALE_MM = 100.0


def _prepare_cad_mesh(mesh: trimesh.Trimesh, scale_mm: float | None, cad_z_up: bool) -> trimesh.Trimesh:
    """Repair open holes/normals when needed, convert Y-up to Z-up, scale to mm, and ground Z=0."""
    if not mesh.is_watertight:
        trimesh.repair.fill_holes(mesh)
    if not mesh.is_winding_consistent:
        trimesh.repair.fix_normals(mesh)

    if cad_z_up:
        rot_x_90 = trimesh.transformations.rotation_matrix(np.pi / 2.0, [1.0, 0.0, 0.0])
        mesh.apply_transform(rot_x_90)

    if scale_mm is not None:
        max_extent = float(np.max(mesh.extents))
        if max_extent > 1e-6:
            mesh.apply_scale(scale_mm / max_extent)

    if cad_z_up:
        mesh.vertices[:, 2] -= float(mesh.bounds[0][2])

    return mesh


def export_model_file(
    source_glb_path: Path,
    export_dir: Path,
    model_id: str,
    model_name: str,
    fmt: str,
    scale_mm: float | None = None,
) -> tuple[Path, str, str]:
    """
    Validate model and export format, convert via Trimesh if needed, and return
    (export_path, media_type, download_filename).
    For STL exports, automatically repairs holes/normals, converts Y-up to Z-up,
    grounds the base at Z=0, and scales max extent to scale_mm (default 100 mm).
    """
    fmt_lower = fmt.lower().strip()
    if fmt_lower not in SUPPORTED_EXPORT_FORMATS:
        raise ValidationError(
            f"Unsupported export format '{fmt}'. Supported formats: {', '.join(SUPPORTED_EXPORT_FORMATS.keys())}."
        )

    if not source_glb_path.exists():
        raise NotFoundError("Generated model file does not exist on disk.")

    safe_stem = "".join(c if c.isalnum() or c in "-_" else "_" for c in model_name).strip("_") or f"model_{model_id[:8]}"
    info = SUPPORTED_EXPORT_FORMATS[fmt_lower]

    if fmt_lower == "glb" and scale_mm is None:
        return source_glb_path, info["media_type"], f"{safe_stem}{info['extension']}"

    effective_scale_mm = scale_mm if scale_mm is not None else (DEFAULT_STL_SCALE_MM if fmt_lower == "stl" else None)
    scale_tag = f"_{effective_scale_mm:g}mm" if effective_scale_mm is not None else ""
    download_filename = f"{safe_stem}{scale_tag}{info['extension']}"

    export_dir.mkdir(parents=True, exist_ok=True)
    target_path = export_dir / f"{model_id}{scale_tag}.{fmt_lower}"

    if not target_path.exists():
        mesh = trimesh.load(str(source_glb_path), force="mesh")
        if fmt_lower == "stl" or scale_mm is not None:
            mesh = _prepare_cad_mesh(mesh, scale_mm=effective_scale_mm, cad_z_up=(fmt_lower == "stl"))
        exported_data = mesh.export(file_type=fmt_lower)
        if isinstance(exported_data, str):
            target_path.write_text(exported_data, encoding="utf-8")
        else:
            target_path.write_bytes(exported_data)

    return target_path, info["media_type"], download_filename
