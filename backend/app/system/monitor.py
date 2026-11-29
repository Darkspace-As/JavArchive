from datetime import datetime, timezone

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from app.catalog.tables import service_heartbeats


def utc(value=None):
    value = value or datetime.now(timezone.utc)
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def pulse(db, service):
    insert = pg_insert if db.get_bind().dialect.name == "postgresql" else sqlite_insert
    stmt = insert(service_heartbeats).values(service=service, seen_at=utc())
    db.execute(stmt.on_conflict_do_update(index_elements=["service"],
                                        set_={"seen_at": stmt.excluded.seen_at}))
    db.commit()


def statuses(db, now=None):
    now = utc(now)
    rows = {r["service"]: r["seen_at"] for r in db.execute(sa.select(service_heartbeats)).mappings()}
    result = {}
    for service in ("worker", "scheduler"):
        last = rows.get(service)
        age = max(0, (now-utc(last)).total_seconds()) if last else None
        result[service] = {"last_seen": last, "age_seconds": age,
                           "status": "unknown" if age is None else "recent" if age <= 90 else "stale"}
    return result
