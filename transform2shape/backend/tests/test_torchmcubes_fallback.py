import importlib.util
import sys

import numpy as np
import torch

from app.services.torchmcubes_fallback import marching_cubes
from app.services.triposr_service import TripoSRService


def test_fallback_returns_torchmcubes_axis_order_and_integer_faces():
    axis = np.arange(16, dtype=np.float32)
    x, y, z = np.meshgrid(axis, axis, axis, indexing="ij")
    field = 1.0 - ((x - 4.0) ** 2 + (y - 7.0) ** 2 + (z - 10.0) ** 2)

    vertices, faces = marching_cubes(torch.from_numpy(field), threshold=0.0)

    assert vertices.ndim == 2 and vertices.shape[1] == 3
    assert faces.ndim == 2 and faces.shape[1] == 3
    assert faces.dtype == torch.long
    center = vertices.mean(dim=0)
    torch.testing.assert_close(center, torch.tensor([10.0, 7.0, 4.0]), atol=0.2, rtol=0.0)


def test_fallback_module_remains_discoverable(monkeypatch):
    monkeypatch.delitem(sys.modules, "torchmcubes", raising=False)

    TripoSRService._install_marching_cubes_fallback()

    assert importlib.util.find_spec("torchmcubes") is not None
