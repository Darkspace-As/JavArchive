"""Single administrator, local-only cookie sessions."""
import hashlib
import hmac
import secrets
import threading
import time
from collections import deque
from datetime import datetime, timedelta, timezone
from typing import Annotated

import sqlalchemy as sa
from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.catalog.tables import admin_sessions
from app.core.config import get_settings
from app.database.session import session
from app.security import audit

COOKIE = "javarchive_session"
TTL = 8 * 60 * 60
DB = Annotated[Session, Depends(session)]
_attempts = deque()
_lock = threading.Lock()


def credentials():
    settings = get_settings()
    password = settings.admin_password.get_secret_value() if settings.admin_password else ""
    if len(password) < 16 or password.startswith("replace_with_"):
        raise HTTPException(503, "Administrator password not configured")
    return settings.admin_username, password


def digest(token):
    username, password = credentials()
    key = hashlib.sha256((username + "\0" + password).encode()).digest()
    return hmac.new(key, token.encode(), hashlib.sha256).hexdigest()


def authenticate(username, password):
    expected_user, expected_password = credentials()
    with _lock:
        now = time.monotonic()
        while _attempts and _attempts[0] <= now - 60:
            _attempts.popleft()
        if len(_attempts) >= 8:
            raise HTTPException(429, "Too many login attempts; retry in one minute")
        valid_user = secrets.compare_digest(username.encode(), expected_user.encode())
        valid_password = secrets.compare_digest(password.encode(), expected_password.encode())
        if not (valid_user and valid_password):
            _attempts.append(now)
            raise HTTPException(401, "Invalid credentials")
        _attempts.clear()
    return expected_user


def issue_session(db, previous=None):
    now = datetime.now(timezone.utc)
    db.execute(admin_sessions.delete().where(admin_sessions.c.expires_at <= now))
    if previous and len(previous) <= 128:
        db.execute(admin_sessions.delete().where(admin_sessions.c.token_hash == digest(previous)))
    token = secrets.token_urlsafe(32)
    db.execute(admin_sessions.insert().values(
        token_hash=digest(token), expires_at=now + timedelta(seconds=TTL)
    ))
    db.commit()
    return token


def require_admin(request: Request, db: DB):
    token = request.cookies.get(COOKIE, "")
    if not token or len(token) > 128:
        raise HTTPException(401, "Login required")
    valid = db.scalar(sa.select(admin_sessions.c.token_hash).where(
        admin_sessions.c.token_hash == digest(token),
        admin_sessions.c.expires_at > datetime.now(timezone.utc),
    ))
    if valid is None:
        raise HTTPException(401, "Session expired or invalid")
    return credentials()[0]


def revoke_session(db, token, *, log_logout=False):
    if token and len(token) <= 128:
        result = db.execute(admin_sessions.delete().where(admin_sessions.c.token_hash == digest(token)))
        if log_logout and result.rowcount:
            audit.record(db, 'logout')
        db.commit()
