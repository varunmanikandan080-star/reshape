from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import trimesh

from app.core.logging import logger


def _extruded_mesh(points: np.ndarray, color: tuple[int, int, int], depth: float, scale: float) -> trimesh.Trimesh:
    """Build a watertight, vertex-colored prism from a convex 2D contour."""
    center = points.mean(axis=0)
    points_3d = np.column_stack((points[:, 0] / scale, -(points[:, 1]) / scale))
    center_3d = np.array([center[0] / scale, -center[1] / scale])
    count = len(points_3d)

    bottom_y = -depth / 2.0
    top_y = depth / 2.0
    vertices = np.vstack(
        [
            [center_3d[0], bottom_y, center_3d[1]],
            np.column_stack((points_3d[:, 0], np.full(count, bottom_y), points_3d[:, 1])),
            [center_3d[0], top_y, center_3d[1]],
            np.column_stack((points_3d[:, 0], np.full(count, top_y), points_3d[:, 1])),
        ]
    )

    bottom_center = 0
    bottom_start = 1
    top_center = count + 1
    top_start = count + 2
    signed_area = float(
        np.sum(
            points_3d[:, 0] * np.roll(points_3d[:, 1], -1)
            - np.roll(points_3d[:, 0], -1) * points_3d[:, 1]
        )
    )
    top_faces: list[list[int]] = []
    bottom_faces: list[list[int]] = []
    side_faces: list[list[int]] = []
    for index in range(count):
        next_index = (index + 1) % count
        bottom_a = bottom_start + index
        bottom_b = bottom_start + next_index
        top_a = top_start + index
        top_b = top_start + next_index
        if signed_area >= 0:
            top_faces.append([top_center, top_b, top_a])
            bottom_faces.append([bottom_center, bottom_a, bottom_b])
            side_faces.extend([[bottom_a, top_a, top_b], [bottom_a, top_b, bottom_b]])
        else:
            top_faces.append([top_center, top_a, top_b])
            bottom_faces.append([bottom_center, bottom_b, bottom_a])
            side_faces.extend([[bottom_a, bottom_b, top_b], [bottom_a, top_b, top_a]])

    faces = np.asarray(top_faces + bottom_faces + side_faces, dtype=np.int64)
    rgba = np.asarray([*color, 255], dtype=np.uint8)
    vertex_colors = np.tile(rgba, (len(vertices), 1))
    return trimesh.Trimesh(vertices=vertices, faces=faces, vertex_colors=vertex_colors, process=False)


def extract_colored_shapes(image_path: Path, output_path: Path) -> int:
    """
    Detect large, saturated regions on a light background and extrude them into
    one colored GLB. Returns the number of extracted solids, or zero when the
    image does not look like a flat geometric-shape sheet.
    """
    image = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
    if image is None or image.size == 0:
        return 0

    height, width = image.shape[:2]
    image_area = float(height * width)
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    saturation = hsv[:, :, 1]
    value = hsv[:, :, 2]
    light_background = ((saturation < 35) & (value > 210)).mean()
    if light_background < 0.35:
        return 0

    mask = ((saturation > 45) & (value > 35)).astype(np.uint8) * 255
    kernel = np.ones((5, 5), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    min_area = max(1500.0, image_area * 0.003)
    components: list[tuple[np.ndarray, float]] = []
    for contour in contours:
        area = float(cv2.contourArea(contour))
        if area < min_area:
            continue
        hull_area = float(cv2.contourArea(cv2.convexHull(contour)))
        if hull_area <= 0 or area / hull_area < 0.88:
            continue
        perimeter = float(cv2.arcLength(contour, True))
        polygon = cv2.approxPolyDP(contour, max(1.0, perimeter * 0.006), True).reshape(-1, 2).astype(np.float64)
        if len(polygon) < 3 or len(polygon) > 64:
            polygon = cv2.convexHull(contour).reshape(-1, 2).astype(np.float64)
        if len(polygon) >= 3:
            components.append((polygon, area))

    # A normal photograph can have many saturated regions; require a small,
    # clean set of large components before treating it as a shape sheet.
    if not 2 <= len(components) <= 12:
        return 0

    components.sort(key=lambda item: (float(item[0][:, 1].min()), float(item[0][:, 0].min())))
    scale = float(max(width, height))
    meshes: list[trimesh.Trimesh] = []
    for polygon, area in components:
        component_mask = np.zeros((height, width), dtype=np.uint8)
        cv2.fillPoly(component_mask, [polygon.astype(np.int32)], 255)
        pixels = image[component_mask > 0]
        b, g, r = np.median(pixels[:, :3], axis=0).astype(np.uint8)
        x, y, w, h = cv2.boundingRect(polygon.astype(np.int32))
        depth = max(0.06, min(0.22, (max(w, h) / scale) * 0.16))
        meshes.append(_extruded_mesh(polygon, (int(r), int(g), int(b)), depth, scale))

    if not meshes:
        return 0
    combined = trimesh.util.concatenate(meshes)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(combined.export(file_type="glb"))
    logger.info("Structured extraction created %d colored solids from %s", len(meshes), image_path.name)
    return len(meshes)
