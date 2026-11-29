from datetime import date
from uuid import uuid4

import sqlalchemy as sa
from sqlalchemy.orm import Session

from app.catalog import search, tables as t


def test_filters_hydration_and_calendar():
    engine = sa.create_engine("sqlite://")
    t.metadata.create_all(engine)
    with Session(engine) as db:
        person, tag, a, b, c = [uuid4() for _ in range(5)]
        db.execute(t.people.insert().values(id=person, name="テスト", name_key="テスト"))
        db.execute(t.tags.insert().values(id=tag, name="测试", name_key="测试"))
        for id_, title, day, archived in ((a, "测试 Alpha", date(2025, 1, 1), False),
                (b, "Alpha Beta", date(2025, 1, 2), False), (c, "Alpha", None, True)):
            db.execute(t.works.insert().values(id=id_, title=title, release_date=day,
                       duration_minutes=90, archived=archived))
            db.execute(t.work_identifiers.insert().values(work_id=id_, namespace="fixture", value=str(id_)))
        db.execute(t.work_people.insert().values(work_id=a, entity_id=person))
        db.execute(t.work_tags.insert().values(work_id=a, entity_id=tag))
        db.commit()
        filters = search.Filters(q="テスト", people_id=person, tag_id=tag, duration_min=80,
                                date_to=date(2025, 1, 1))
        assert search.count(db, filters) == 1
        result = search.page(db, filters)
        assert result[0].id == a and result[0].people_ids == [person]
        assert result[0].tag_ids == [tag]
        assert [w.id for w in search.page(db, search.Filters(q="Alpha"))] == [b, a]
        assert search.count(db, search.Filters(q="Alpha", include_archived=True)) == 3
        assert search.count(db, search.Filters(q="Alpha Beta", mode="fulltext")) == 1
        assert search.count(db, search.Filters(q="%")) == 0
        assert len(search.calendar(db, date(2025, 1, 1), date(2025, 1, 31))) == 2
    engine.dispose()


def test_query_count_is_bounded():
    engine = sa.create_engine("sqlite://")
    t.metadata.create_all(engine)
    with Session(engine) as db:
        for i in range(30):
            id_ = uuid4()
            db.execute(t.works.insert().values(id=id_, title=f"Fixture {i}"))
            db.execute(t.work_identifiers.insert().values(
                work_id=id_, namespace="test", value=f"fixture-{i:03}"))
        db.commit()
        calls = []

        @sa.event.listens_for(engine, "before_cursor_execute")
        def track(*_):
            calls.append(1)

        assert search.count(db, search.Filters()) == 30
        assert len(search.page(db, search.Filters(), 24)) == 24
        assert len(calls) == 5
    engine.dispose()
