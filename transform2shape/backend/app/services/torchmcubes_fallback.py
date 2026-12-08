import numpy as np
import torch
from skimage.measure import marching_cubes as skimage_marching_cubes


def marching_cubes(
    volume: torch.Tensor,
    threshold: float,
) -> tuple[torch.Tensor, torch.Tensor]:
    if volume.ndim != 3:
        raise ValueError(f"Expected a 3D scalar field, got a {volume.ndim}D tensor.")

    cpu_volume = volume.detach().to(device="cpu", dtype=torch.float32).contiguous().numpy()
    vertices, faces, _, _ = skimage_marching_cubes(
        cpu_volume,
        level=float(threshold),
        allow_degenerate=False,
    )
    vertices = np.ascontiguousarray(vertices[:, ::-1])
    return (
        torch.as_tensor(vertices, dtype=volume.dtype, device=volume.device),
        torch.as_tensor(faces, dtype=torch.long, device=volume.device),
    )
