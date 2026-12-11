from pathlib import Path

import pytest

from app.api.routes import export, models
from app.api.routes.auth import AuthenticatedUser, get_current_user
from app.core import job_manager
from app.main import app


@pytest.fixture(autouse=True)
def mock_supabase_services(monkeypatch: pytest.MonkeyPatch):
    user = AuthenticatedUser(
        id="test-user",
        email="test@example.com",
        name="Test User",
    )
    objects: dict[str, bytes] = {}

    monkeypatch.setitem(app.dependency_overrides, get_current_user, lambda: user)
    monkeypatch.setattr(
        job_manager,
        "upload_model_file",
        lambda path, key: objects.__setitem__(key, Path(path).read_bytes()),
    )
    monkeypatch.setattr(
        models,
        "create_model_signed_url",
        lambda key: f"https://storage.example/{key}",
    )
    monkeypatch.setattr(
        models,
        "delete_model_file",
        lambda key: objects.pop(key, None),
    )
    monkeypatch.setattr(export, "download_model_file", lambda key: objects[key])
