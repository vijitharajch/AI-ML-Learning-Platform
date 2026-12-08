import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from fastapi import Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from .database import get_db
from .models import User, UserSession

_password_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    """Hash a plaintext password with Argon2id."""
    return _password_hasher.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against an Argon2 password hash."""
    try:
        return _password_hasher.verify(password_hash, plain_password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def _hash_session_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def get_session_cookie_name() -> str:
    return os.getenv("SESSION_COOKIE_NAME", "learnml_session").strip() or "learnml_session"


def get_session_ttl_seconds() -> int:
    try:
        hours = int(os.getenv("SESSION_TTL_HOURS", "168"))
    except ValueError:
        hours = 168
    return max(hours, 1) * 3600


def get_cookie_settings() -> dict:
    """Return environment-aware cookie security settings for local dev and production."""
    env = (os.getenv("ENVIRONMENT") or os.getenv("APP_ENV") or "development").strip().lower()
    raw_secure = os.getenv("COOKIE_SECURE", "").strip().lower()
    if raw_secure in ("true", "1", "yes"):
        secure = True
    elif raw_secure in ("false", "0", "no"):
        secure = False
    else:
        secure = env == "production"

    raw_samesite = os.getenv("COOKIE_SAMESITE", "").strip().lower()
    if raw_samesite in ("lax", "strict", "none"):
        samesite = raw_samesite
    else:
        samesite = "none" if secure else "lax"

    if samesite == "none":
        secure = True

    return {
        "httponly": True,
        "secure": secure,
        "samesite": samesite,
        "path": "/",
    }


def create_user_session(db: Session, user: User, response: Response) -> str:
    """Create a DB-backed opaque session and attach it as an HTTP-only cookie."""
    raw_token = secrets.token_urlsafe(32)
    ttl_seconds = get_session_ttl_seconds()
    expires_at = datetime.now(timezone.utc) + timedelta(seconds=ttl_seconds)

    session_row = UserSession(
        user_id=user.id,
        token_hash=_hash_session_token(raw_token),
        expires_at=expires_at,
    )
    db.add(session_row)
    db.commit()

    cookie_cfg = get_cookie_settings()
    response.set_cookie(
        key=get_session_cookie_name(),
        value=raw_token,
        max_age=ttl_seconds,
        **cookie_cfg,
    )
    return raw_token


def extract_session_token(request: Request) -> Optional[str]:
    cookie_token = request.cookies.get(get_session_cookie_name())
    if cookie_token:
        return cookie_token.strip()

    auth_header = request.headers.get("Authorization", "")
    if auth_header.lower().startswith("bearer "):
        bearer = auth_header[7:].strip()
        if bearer:
            return bearer
    return None


def revoke_user_session(request: Request, response: Response, db: Session) -> None:
    """Revoke the active session in the database and clear the HTTP-only cookie."""
    raw_token = extract_session_token(request)
    if raw_token:
        token_hash = _hash_session_token(raw_token)
        db.query(UserSession).filter(UserSession.token_hash == token_hash).delete()
        db.commit()

    cookie_cfg = get_cookie_settings()
    response.delete_cookie(
        key=get_session_cookie_name(),
        path=cookie_cfg["path"],
        httponly=cookie_cfg["httponly"],
        secure=cookie_cfg["secure"],
        samesite=cookie_cfg["samesite"],
    )


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    """Resolve and validate the currently authenticated user from the session cookie or Bearer token."""
    raw_token = extract_session_token(request)
    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    token_hash = _hash_session_token(raw_token)
    session_row = db.query(UserSession).filter(UserSession.token_hash == token_hash).first()
    if not session_row:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session",
        )

    expires_at = session_row.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= datetime.now(timezone.utc):
        db.delete(session_row)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired",
        )

    user = db.query(User).filter(User.id == session_row.user_id).first()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or inactive user",
        )

    return user


def get_optional_current_user(request: Request, db: Session = Depends(get_db)) -> Optional[User]:
    """Return the authenticated user if a valid session exists, otherwise None."""
    try:
        return get_current_user(request, db)
    except HTTPException:
        return None
