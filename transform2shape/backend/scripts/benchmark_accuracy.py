"""
Quantitative 3D reconstruction accuracy benchmark:
Computes bidirectional Chamfer Distance and normalized bounding-box error
between a predicted mesh and a ground-truth reference CAD mesh.

Usage:
    python scripts/benchmark_accuracy.py <predicted.glb> <ground_truth.glb>
"""
import sys
from pathlib import Path
import numpy as np
import trimesh


def _normalize(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    mesh = mesh.copy()
    center = (mesh.bounds[0] + mesh.bounds[1]) / 2.0
    mesh.vertices -= center
    max_extent = float(np.max(mesh.extents))
    if max_extent > 1e-6:
        mesh.apply_scale(2.0 / max_extent)
    return mesh


def evaluate_meshes(pred_path: Path, gt_path: Path, n_samples: int = 5000) -> dict:
    pred = _normalize(trimesh.load(str(pred_path), force="mesh"))
    gt = _normalize(trimesh.load(str(gt_path), force="mesh"))

    pts_pred, _ = trimesh.sample.sample_surface(pred, n_samples)
    pts_gt, _ = trimesh.sample.sample_surface(gt, n_samples)

    _, d_p2g, _ = trimesh.proximity.closest_point(gt, pts_pred)
    _, d_g2p, _ = trimesh.proximity.closest_point(pred, pts_gt)

    chamfer_l2 = float(np.mean(d_p2g ** 2) + np.mean(d_g2p ** 2))
    bbox_err = np.abs(pred.extents - gt.extents)

    return {
        "chamfer_l2": round(chamfer_l2, 6),
        "bbox_abs_error": [round(float(x), 4) for x in bbox_err],
        "pred_watertight": bool(pred.is_watertight),
        "gt_watertight": bool(gt.is_watertight),
    }


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python scripts/benchmark_accuracy.py <predicted.glb> <ground_truth.glb>")
        sys.exit(1)
    metrics = evaluate_meshes(Path(sys.argv[1]), Path(sys.argv[2]))
    print(metrics)
