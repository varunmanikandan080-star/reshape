import pytest
import trimesh

from app.services.triposr_service import TripoSRService


def test_triposr_mesh_is_oriented_for_y_up_viewer():
    service = TripoSRService()
    service._ensure_repo_on_path()
    mesh = trimesh.creation.box(extents=[1.0, 2.0, 3.0])
    front_marker = trimesh.creation.box(extents=[0.1, 0.1, 0.1])
    front_marker.apply_translation([1.0, 0.0, 0.0])

    oriented = service._orient_mesh_for_viewer(mesh)
    oriented_marker = service._orient_mesh_for_viewer(front_marker)

    assert oriented.extents.tolist() == pytest.approx([2.0, 3.0, 1.0])
    assert oriented_marker.center_mass[2] > 0
