"""Fixed event vocabulary; no credentials, requests, IPs or tokens in events."""
from uuid import uuid4

from app.catalog.tables import security_events

EVENTS = frozenset(("login_success", "login_failed", "logout", "sessions_revoked"))


def record(db, event):
    if event not in EVENTS:
        raise ValueError("Unknown security event")
    db.execute(security_events.insert().values(id=uuid4(), event=event))
