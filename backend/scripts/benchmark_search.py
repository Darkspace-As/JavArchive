"""100k synthetic rows in one rolled-back transaction; isolated PostgreSQL only.

Run from backend after migration with JAVARCHIVE_BENCHMARK=1 and a dedicated
POSTGRES_DB ending _test. No persistent fixture writes.
"""
import os
from datetime import date
from statistics import quantiles
import json
import platform
from time import perf_counter
from uuid import uuid4

import sqlalchemy as sa
from sqlalchemy.orm import Session

from app.catalog import search, tables as t
from app.database.session import get_engine


def main():
    if os.getenv("JAVARCHIVE_BENCHMARK") != "1" or not os.getenv("POSTGRES_DB", "").endswith("_test"):
        raise SystemExit("Use an isolated migrated PostgreSQL database ending _test")
    engine = get_engine()
    namespace = "bench-" + uuid4().hex
    print('Benchmark environment:', platform.machine(), platform.system(), 'CPUs:', os.cpu_count(), flush=True)
    report = {}
    with Session(engine) as db:
        if db.scalar(sa.select(sa.func.count()).select_from(t.works)):
            raise SystemExit("Benchmark requires an empty isolated catalog")
        try:
            for start in range(0, 100000, 1000):
                ids = [uuid4() for _ in range(1000)]
                db.execute(t.works.insert(), [
                    {"id": id_, "title": f"Synthetic title {start+i}", "description": "Benchmark fixture",
                     "release_date": date(2025, (start+i)%12+1, 1), "duration_minutes": 90}
                    for i,id_ in enumerate(ids)])
                db.execute(t.work_identifiers.insert(), [
                    {"work_id": id_, "namespace": namespace, "value": f"fixture-{start+i:06d}"}
                    for i,id_ in enumerate(ids)])
            db.execute(sa.text("ANALYZE works"))
            db.execute(sa.text("ANALYZE work_identifiers"))
            for name, filters in (
                ("exact", search.Filters(namespace=namespace, identifier="fixture-099999")),
                ("substring", search.Filters(q="Synthetic title 999")),
                ("fulltext", search.Filters(q="Benchmark fixture", mode="fulltext")),
                ("fuzzy", search.Filters(q="Synthetc title 999", mode="fuzzy", sort="relevance")),
                ("combined", search.Filters(q="Synthetic title 999", date_from=date(2025, 6, 1),
                                            date_to=date(2025, 6, 30), duration_min=60)),
                ("date", search.Filters(date_from=date(2025, 6, 1), date_to=date(2025, 6, 30))),
            ):
                durations = []
                for _ in range(30):
                    started = perf_counter()
                    total = search.count(db, filters)
                    rows = search.page(db, filters, 24)
                    durations.append((perf_counter()-started)*1000)
                    assert rows and total >= len(rows)
                p95 = round(quantiles(durations, n=100)[94], 2)
                report[name] = {"total": total, "p95_ms": p95}
                print(name, "total", total, "p95_ms", p95, flush=True)
            thresholds = {"exact": 100, "substring": 300, "fulltext": 300,
                          "fuzzy": 300, "combined": 500}
            print("Performance acceptance:", json.dumps({
                name: {"target_ms": limit, "met": report[name]["p95_ms"] <= limit}
                for name, limit in thresholds.items()}), flush=True)
        finally:
            db.rollback()


if __name__ == "__main__":
    main()
