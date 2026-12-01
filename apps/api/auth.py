"""Token auth and role-based access. Tenant id comes from the token, never the body."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta

from fastapi import Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from apps.api.db import get_db
from apps.api.models import User


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 120_000)
    return f"{salt.hex()}:{digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt_hex, digest_hex = stored.split(":", 1)
        candidate = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), 120_000)
        return hmac.compare_digest(candidate.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def issue_token(user: User, db: Session) -> str:
    user.token = secrets.token_urlsafe(32)
    user.token_expires = datetime.now(UTC) + timedelta(hours=12)
    db.commit()
    return str(user.token)


def current_user(
    authorization: str | None = Header(default=None), db: Session = Depends(get_db)
) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    token = authorization[7:].strip()
    user = db.scalar(select(User).where(User.token == token))
    if user is None or user.token_expires is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    expires = user.token_expires
    if expires.tzinfo is None:  # SQLite drops timezone info
        expires = expires.replace(tzinfo=UTC)
    if expires < datetime.now(UTC):
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return user


def require_write(user: User = Depends(current_user)) -> User:
    if user.role not in {"partner", "ca"}:
        raise HTTPException(status_code=403, detail="Write access requires partner or CA role")
    return user
