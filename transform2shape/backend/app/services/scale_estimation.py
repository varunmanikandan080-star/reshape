from __future__ import annotations

from pathlib import Path
import cv2
import numpy as np


def estimate_scale_mm_from_aruco(
    image_path: Path,
    marker_size_mm: float = 50.0,
) -> float | None:
    """
    Detect an ArUco calibration marker (DICT_4X4_50) in the image and estimate
    the full-image physical span in millimeters based on pixel-to-mm ratio.
    Returns None if no marker is detected.
    """
    if not hasattr(cv2, "aruco"):
        return None

    img = cv2.imread(str(image_path))
    if img is None:
        return None

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
    detector = cv2.aruco.ArucoDetector(dictionary, cv2.aruco.DetectorParameters())
    corners, ids, _ = detector.detectMarkers(gray)
    if ids is None or len(corners) == 0:
        return None

    pts = corners[0][0]
    side_lengths = [
        float(np.linalg.norm(pts[i] - pts[(i + 1) % 4]))
        for i in range(4)
    ]
    avg_px = float(np.mean(side_lengths))
    if avg_px <= 1e-3:
        return None

    mm_per_px = marker_size_mm / avg_px
    max_dim_px = float(max(img.shape[0], img.shape[1]))
    return round(max_dim_px * mm_per_px, 2)
