import pytest
from fastapi import HTTPException

from fastapi.security import HTTPAuthorizationCredentials

from app.api.routes import auth
from app.api.routes.auth import get_current_user


def test_missing_bearer_token_is_rejected():
    with pytest.raises(HTTPException) as exc:
        get_current_user(None)

    assert exc.value.status_code == 401


def test_supabase_access_token_resolves_user(monkeypatch: pytest.MonkeyPatch):
    class FakeResponse:
        status_code = 200

        @staticmethod
        def json():
            return {
                "id": "supabase-user-id",
                "email": "user@example.com",
                "user_metadata": {"name": "Test User"},
            }

        @staticmethod
        def raise_for_status():
            return None

    monkeypatch.setattr(auth.settings, "SUPABASE_URL", "https://project.supabase.co")
    monkeypatch.setattr(auth.settings, "SUPABASE_PUBLISHABLE_KEY", "publishable-key")
    monkeypatch.setattr(auth.httpx, "get", lambda *args, **kwargs: FakeResponse())

    user = get_current_user(
        HTTPAuthorizationCredentials(scheme="Bearer", credentials="access-token")
    )

    assert user.id == "supabase-user-id"
    assert user.email == "user@example.com"
    assert user.name == "Test User"
