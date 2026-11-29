from datetime import datetime, timezone
import os

import sqlalchemy as sa
from fastapi import APIRouter, Depends, Query, Response

from app.catalog import tables as t
from app.security import audit, auth
from app.security.policy import policy
from app.system.monitor import statuses
from app.system.backup_status import read_report

router = APIRouter(prefix="/system", dependencies=[Depends(auth.require_admin)])


@router.get("/status")
def status(db: auth.DB):
    tasks = t.collection_tasks
    counts = {row['status']: row['count'] for row in db.execute(sa.select(
        tasks.c.status, sa.func.count().label("count")).group_by(tasks.c.status)).mappings()}
    sessions = db.scalar(sa.select(sa.func.count()).select_from(t.admin_sessions).where(
        t.admin_sessions.c.expires_at > datetime.now(timezone.utc)))
    return {"database": "connected", "services": statuses(db), "tasks": counts,
            "active_sessions": sessions, "secure_cookie": policy.secure_cookie,
            "private_hosts_configured": len(policy.hosts) > 2,
            "plugin_boundary": ("offline_container_and_trusted_online_process"
                                if os.getenv("JAVARCHIVE_OFFLINE_SOCKET") else "trusted_process_only")}


@router.get("/backup-status")
def backup_status():
    return read_report()


@router.get("/security-events")
def events(db: auth.DB, limit: int = Query(30, ge=1, le=100),
           offset: int = Query(0, ge=0)):
    return [dict(row) for row in db.execute(sa.select(t.security_events).order_by(
        t.security_events.c.created_at.desc(), t.security_events.c.id)
        .limit(limit).offset(offset)).mappings()]


@router.post("/revoke-sessions", status_code=204)
def revoke_sessions(db: auth.DB):
    db.execute(t.admin_sessions.delete())
    audit.record(db, "sessions_revoked")
    db.commit()
    response = Response(status_code=204)
    response.delete_cookie(auth.COOKIE, path="/api/v1", httponly=True,
                           samesite="strict", secure=policy.secure_cookie)
    return response
