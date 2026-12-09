import hashlib
import hmac
import secrets
import uuid
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.errors import ValidationError
from app.db.database import get_db
from app.db.models import User

router = APIRouter(tags=["auth"])


class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=6, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


class UserPublic(BaseModel):
    id: str
    name: str
    email: str


class AuthResponse(BaseModel):
    user: UserPublic
    token: str


def _hash_password(password: str, salt: str | None = None) -> str:
    salt_hex = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt_hex.encode("utf-8"),
        100_000,
    ).hex()
    return f"{salt_hex}${digest}"


def _verify_password(password: str, stored_hash: str) -> bool:
    if "$" not in stored_hash:
        return False
    salt_hex, _ = stored_hash.split("$", 1)
    expected = _hash_password(password, salt=salt_hex)
    return hmac.compare_digest(expected, stored_hash)


@router.post("/api/auth/register", response_model=AuthResponse)
def register_user(payload: RegisterRequest, db: Session = Depends(get_db)):
    clean_email = payload.email.strip().lower()
    if "@" not in clean_email or "." not in clean_email.split("@")[-1]:
        raise ValidationError("Please enter a valid email address.")

    existing = db.query(User).filter(User.email == clean_email).first()
    if existing:
        raise ValidationError("An account with this email already exists. Please sign in.")

    user = User(
        id=uuid.uuid4().hex,
        name=payload.name.strip(),
        email=clean_email,
        password_hash=_hash_password(payload.password),
    )
    db.add(user)
    db.commit()

    return AuthResponse(
        user=UserPublic(id=user.id, name=user.name, email=user.email),
        token=secrets.token_urlsafe(32),
    )


@router.post("/api/auth/login", response_model=AuthResponse)
def login_user(payload: LoginRequest, db: Session = Depends(get_db)):
    clean_email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == clean_email).first()
    if not user or not _verify_password(payload.password, user.password_hash):
        raise ValidationError("Invalid email or password.")

    return AuthResponse(
        user=UserPublic(id=user.id, name=user.name, email=user.email),
        token=secrets.token_urlsafe(32),
    )
