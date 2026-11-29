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


def test_candidate_union_deduplication_and_filter_semantics():
    engine = sa.create_engine("sqlite://")
    t.metadata.create_all(engine)
    with Session(engine) as db:
        a, b, c, person, studio, tag = [uuid4() for _ in range(6)]
        db.execute(t.people.insert().values(id=person, name="Needle", name_key="needle"))
        db.execute(t.studios.insert().values(id=studio, name="Studio", name_key="studio"))
        db.execute(t.tags.insert().values(id=tag, name="Needle", name_key="needle"))
        for id_, archived in ((a, False), (b, False), (c, True)):
            db.execute(t.works.insert().values(id=id_, title="Needle" if id_ == a else "Other",
                       studio_id=studio if id_ == b else None, archived=archived))
            db.execute(t.work_identifiers.insert().values(
                work_id=id_, namespace="fixture", value="needle" if id_ == a else str(id_)))
        for id_ in (a, c):
            for lang in ("en", "ja"):
                db.execute(t.works_aliases.insert().values(
                    entity_id=id_, language=lang, name="Needle", name_key="needle"))
        db.execute(t.work_people.insert().values(work_id=a, entity_id=person))
        db.execute(t.work_tags.insert().values(work_id=a, entity_id=tag))
        db.execute(t.people_aliases.insert().values(
            entity_id=person, language="en", name="Needle", name_key="needle"))
        db.execute(t.studios_aliases.insert().values(
            entity_id=studio, language="en", name="Needle", name_key="needle"))
        db.commit()
        for mode in ("substring", "fulltext", "fuzzy"):
            filters = search.Filters(q="Needle", mode=mode, sort="relevance")
            assert search.count(db, filters) == 2
            assert [w.id for w in search.page(db, filters)] == [a, b]
            assert [w.id for w in search.page(db, filters, 1, 1)] == [b]
        assert search.count(db, search.Filters(q="Needle", include_archived=True)) == 3
        assert search.count(db, search.Filters(q="Needle", people_id=person)) == 1
        assert search.count(db, search.Filters(q="Needle", namespace="other")) == 0
        assert search.count(db, search.Filters(q="_%")) == 0
    engine.dispose()
