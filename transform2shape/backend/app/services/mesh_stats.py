from dataclasses import dataclass
from pathlib import Path
import numpy as np
import trimesh


@dataclass
class MeshAnalysisResult:
    processed_glb_path: Path
    vertex_count: int
    polygon_count: int
    file_size: int
    texture_available: bool
    validation_status: str
    validation_details: dict
    normalized_dimensions: dict


def _detect_texture_availability(mesh_or_scene) -> bool:
    if isinstance(mesh_or_scene, trimesh.Scene):
        for geom in mesh_or_scene.geometry.values():
            if _detect_texture_availability(geom):
                return True
        return False

    visual = getattr(mesh_or_scene, "visual", None)
    if visual is None:
        return False

    kind = getattr(visual, "kind", None)
    if kind == "texture":
        return True
    if kind == "vertex":
        colors = getattr(visual, "vertex_colors", None)
        if colors is not None and len(colors) > 0:
            # Check if colors are not all identical uniform default
            unique_rows = np.unique(colors[:, :3], axis=0)
            return len(unique_rows) > 1
    if hasattr(visual, "material") and visual.material is not None:
        if getattr(visual.material, "image", None) is not None:
            return True
    return False


def process_and_validate_mesh(raw_mesh_path: Path, output_glb_path: Path) -> MeshAnalysisResult:
    """
    Load generated mesh via Trimesh, validate geometry, perform safe cleanup,
    center & normalize scale for display, and export a processed GLB.
    """
    loaded = trimesh.load(str(raw_mesh_path), force="mesh")

    if isinstance(loaded, trimesh.Scene):
        geoms = [g for g in loaded.geometry.values() if isinstance(g, trimesh.Trimesh) and len(g.vertices) > 0]
        if not geoms:
            raise ValueError("Generated 3D scene contains no valid mesh geometry.")
        mesh = trimesh.util.concatenate(geoms)
    elif isinstance(loaded, trimesh.Trimesh):
        mesh = loaded
    else:
        raise ValueError(f"Unsupported mesh type loaded: {type(loaded)}")

    if len(mesh.vertices) == 0 or len(mesh.faces) == 0:
        raise ValueError("Generated mesh has zero vertices or faces.")

    # Check for NaN/Inf
    if not np.isfinite(mesh.vertices).all():
        raise ValueError("Generated mesh contains non-finite (NaN/Inf) vertex coordinates.")

    # Safe cleanup
    mesh.update_faces(mesh.nondegenerate_faces())
    mesh.update_faces(mesh.unique_faces())
    mesh.remove_unreferenced_vertices()

    if len(mesh.vertices) == 0 or len(mesh.faces) == 0:
        raise ValueError("Mesh became empty after degenerate face removal.")

    if mesh.is_watertight and mesh.volume < 0:
        mesh.invert()

    # Center at origin
    bounds = mesh.bounds
    center = (bounds[0] + bounds[1]) / 2.0
    mesh.vertices = mesh.vertices - center

    # Normalize scale so max extent is 2.0 units
    extents = mesh.extents
    max_extent = float(np.max(extents))
    if max_extent > 1e-6:
        scale_factor = 2.0 / max_extent
        mesh.vertices = mesh.vertices * scale_factor

    norm_extents = mesh.extents
    normalized_dimensions = {
        "x": round(float(norm_extents[0]), 3),
        "y": round(float(norm_extents[1]), 3),
        "z": round(float(norm_extents[2]), 3),
        "unit_label": "normalized",
    }

    is_watertight = bool(mesh.is_watertight)
    is_winding_consistent = bool(mesh.is_winding_consistent)
    is_volume = bool(mesh.is_volume)
    has_open_boundaries = not is_watertight
    normalized_volume = round(float(abs(mesh.volume)), 4) if is_volume else 0.0
    surface_area = round(float(mesh.area), 4)
    print_ready = bool(is_watertight and is_winding_consistent and is_volume)

    # DFM checks: overhang faces (>45 deg downward relative to +Y) and non-manifold edges
    face_normals = mesh.face_normals
    overhang_mask = face_normals[:, 1] < -0.7071
    overhang_pct = round(float(np.mean(overhang_mask) * 100.0), 2) if len(face_normals) > 0 else 0.0
    edges_sorted = np.sort(mesh.edges, axis=1)
    _, edge_counts = np.unique(edges_sorted, axis=0, return_counts=True)
    non_manifold_edges = int(np.sum(edge_counts > 2))

    warnings: list[str] = []
    if has_open_boundaries:
        warnings.append("Mesh has open boundaries (not watertight). STL export will attempt hole-filling, but inspect before 3D printing.")
    if not is_winding_consistent:
        warnings.append("Mesh has inconsistent face winding.")
    if non_manifold_edges > 0:
        warnings.append(f"Mesh has {non_manifold_edges} non-manifold edge(s).")

    validation_status = "VALID" if not warnings else "VALID_WITH_WARNINGS"
    validation_details = {
        "is_watertight": is_watertight,
        "is_winding_consistent": is_winding_consistent,
        "is_volume": is_volume,
        "has_open_boundaries": has_open_boundaries,
        "normalized_volume": normalized_volume,
        "surface_area": surface_area,
        "print_ready": print_ready,
        "print_ready_guaranteed": False,
        "dfm_checks": {
            "overhang_face_pct": overhang_pct,
            "non_manifold_edges": non_manifold_edges,
        },
        "geometry_checks": {
            "finite_vertices": True,
            "nonempty_surface": True,
            "watertight": is_watertight,
            "winding_consistent": is_winding_consistent,
        },
        "accuracy": {
            "measured": False,
            "reason": "A matching ground-truth 3D mesh is required to measure reconstruction accuracy.",
        },
        "warnings": warnings,
    }

    texture_available = _detect_texture_availability(mesh)

    output_glb_path.parent.mkdir(parents=True, exist_ok=True)
    glb_bytes = mesh.export(file_type="glb")
    output_glb_path.write_bytes(glb_bytes)

    return MeshAnalysisResult(
        processed_glb_path=output_glb_path,
        vertex_count=int(len(mesh.vertices)),
        polygon_count=int(len(mesh.faces)),
        file_size=int(output_glb_path.stat().st_size),
        texture_available=texture_available,
        validation_status=validation_status,
        validation_details=validation_details,
        normalized_dimensions=normalized_dimensions,
    )
