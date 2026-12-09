from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import trimesh

from app.core.logging import logger


def create_image_relief(image_path: Path, output_path: Path, grid_size: int = 96) -> Path:
    """Create an image-derived, colored relief when remote AI weights are unavailable."""
    image = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
    if image is None or image.size == 0:
        raise ValueError(f"Unable to read uploaded image '{image_path}'.")

    source_height, source_width = image.shape[:2]
    aspect = source_width / max(source_height, 1)
    cols = max(24, min(grid_size, int(grid_size * aspect)))
    rows = max(24, min(grid_size, int(grid_size / max(aspect, 0.01))))
    small = cv2.resize(image, (cols, rows), interpolation=cv2.INTER_AREA)
    hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV).astype(np.float32)
    saturation = hsv[:, :, 1] / 255.0
    brightness = hsv[:, :, 2] / 255.0
    relief = np.clip(0.025 + 0.20 * np.maximum(saturation, 1.0 - brightness), 0.025, 0.225)

    x_values = np.linspace(-aspect, aspect, cols, dtype=np.float32)
    z_values = np.linspace(1.0, -1.0, rows, dtype=np.float32)
    vertices: list[list[float]] = []
    colors: list[list[int]] = []
    for row in range(rows):
        for col in range(cols):
            b, g, r = small[row, col]
            vertices.append([float(x_values[col]), float(relief[row, col]), float(z_values[row])])
            colors.append([int(r), int(g), int(b), 255])

    bottom_start = len(vertices)
    for row in range(rows):
        for col in range(cols):
            vertices.append([float(x_values[col]), 0.0, float(z_values[row])])
            colors.append([0, 0, 0, 255])

    faces: list[list[int]] = []
    for row in range(rows - 1):
        for col in range(cols - 1):
            a = row * cols + col
            b = a + 1
            c = (row + 1) * cols + col
            d = c + 1
            faces.extend([[a, c, b], [b, c, d]])
            ba, bb, bc, bd = bottom_start + a, bottom_start + b, bottom_start + c, bottom_start + d
            faces.extend([[ba, bb, bc], [bb, bd, bc]])

    # Close the four perimeter walls so the fallback is a valid solid.
    perimeter: list[int] = []
    perimeter.extend(range(cols))
    perimeter.extend(row * cols + cols - 1 for row in range(1, rows))
    perimeter.extend((rows - 1) * cols + col for col in range(cols - 2, -1, -1))
    perimeter.extend(row * cols for row in range(rows - 2, 0, -1))
    for index in range(len(perimeter)):
        current = perimeter[index]
        following = perimeter[(index + 1) % len(perimeter)]
        bc = bottom_start + current
        bf = bottom_start + following
        faces.extend([[current, following, bf], [current, bf, bc]])

    mesh = trimesh.Trimesh(
        vertices=np.asarray(vertices, dtype=np.float32),
        faces=np.asarray(faces, dtype=np.int64),
        vertex_colors=np.asarray(colors, dtype=np.uint8),
        process=False,
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(mesh.export(file_type="glb"))
    logger.warning("Created image-derived relief fallback for %s", image_path.name)
    return output_path
