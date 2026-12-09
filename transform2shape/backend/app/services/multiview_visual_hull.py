from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import trimesh
from skimage.measure import marching_cubes

from app.core.logging import logger


def _prepare_view(path: Path, size: int) -> tuple[np.ndarray, np.ndarray] | None:
    image = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if image is None or image.size == 0:
        return None
    image = cv2.resize(image, (size, size), interpolation=cv2.INTER_AREA)
    border = np.concatenate(
        [image[0, :, :], image[-1, :, :], image[:, 0, :], image[:, -1, :]], axis=0
    ).astype(np.float32)
    background = np.median(border, axis=0)
    distance = np.linalg.norm(image.astype(np.float32) - background, axis=2)
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    mask = ((distance > 22.0) | (hsv[:, :, 1] > 38)).astype(np.uint8)
    kernel = np.ones((3, 3), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

    components, labels, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
    if components <= 1:
        return None
    largest = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    mask = (labels == largest).astype(np.uint8)
    ratio = float(mask.mean())
    if ratio < 0.01 or ratio > 0.90:
        return None
    return image, mask


def create_multiview_visual_hull(
    image_paths: list[Path], output_path: Path, resolution: int = 128, image_size: int = 256
) -> Path:
    """Fuse all turntable silhouettes into a colored watertight visual hull."""
    if len(image_paths) < 2:
        raise ValueError("At least two views are required for multiview fusion.")

    views = [_prepare_view(path, image_size) for path in image_paths]
    if any(view is None for view in views):
        raise ValueError("Could not isolate the foreground in every multiview image.")
    prepared = [view for view in views if view is not None]

    coordinates = np.linspace(-1.0, 1.0, resolution, dtype=np.float32)
    x, y, z = np.meshgrid(coordinates, coordinates, coordinates, indexing="ij")
    occupied = np.ones((resolution, resolution, resolution), dtype=bool)
    angles = np.linspace(0.0, 2.0 * np.pi, len(prepared), endpoint=False)

    for (_, mask), angle in zip(prepared, angles):
        horizontal = x * np.cos(angle) + z * np.sin(angle)
        pixel_x = np.clip(((horizontal + 1.0) * 0.5 * (image_size - 1)).round().astype(np.int32), 0, image_size - 1)
        pixel_y = np.clip(((1.0 - y) * 0.5 * (image_size - 1)).round().astype(np.int32), 0, image_size - 1)
        occupied &= mask[pixel_y, pixel_x].astype(bool)

    if occupied.sum() < 32:
        raise ValueError("The uploaded views do not produce a consistent 3D visual hull.")

    # Pad the volume so marching cubes creates closed outer faces.
    padded = np.pad(occupied.astype(np.float32), 1, mode="constant", constant_values=0)
    vertices, faces, _, _ = marching_cubes(padded, level=0.5)
    vertices = (vertices - 1.0) / max(resolution - 1, 1) * 2.0 - 1.0

    colors: list[list[int]] = []
    for vertex in vertices:
        vx, vy, vz = vertex
        # Use the view facing this surface instead of averaging every camera.
        # Averaging all projections paints unrelated horizontal bands onto the mesh.
        surface_angle = float(np.arctan2(vz, vx) % (2.0 * np.pi))
        preferred = int(np.round(surface_angle / (2.0 * np.pi) * len(prepared))) % len(prepared)
        sample: np.ndarray | None = None
        for offset in range(len(prepared)):
            candidate = (preferred + offset) % len(prepared)
            image, mask = prepared[candidate]
            angle = angles[candidate]
            horizontal = vx * np.cos(angle) + vz * np.sin(angle)
            px = int(np.clip(round((horizontal + 1.0) * 0.5 * (image_size - 1)), 0, image_size - 1))
            py = int(np.clip(round((1.0 - vy) * 0.5 * (image_size - 1)), 0, image_size - 1))
            if mask[py, px]:
                b, g, r = image[py, px]
                sample = np.asarray([r, g, b], dtype=np.uint8)
                break
        rgb = sample if sample is not None else np.asarray([150, 150, 150], dtype=np.uint8)
        colors.append([int(rgb[0]), int(rgb[1]), int(rgb[2]), 255])

    mesh = trimesh.Trimesh(
        vertices=vertices.astype(np.float32),
        faces=faces.astype(np.int64),
        vertex_colors=np.asarray(colors, dtype=np.uint8),
        process=True,
    )
    if not mesh.is_watertight:
        mesh.fill_holes()
    if not mesh.is_watertight:
        raise ValueError("Multiview fusion produced an open mesh; check that the views surround the object.")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(mesh.export(file_type="glb"))
    logger.info("Fused %d uploaded views into a visual hull (%d vertices)", len(prepared), len(mesh.vertices))
    return output_path
