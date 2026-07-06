from app.config import settings
from app.models import Contract, Job, Profile, SavedSearch
from app.services.sync import run_sync
from app.upwork.mock import MockUpworkProvider


def make_provider() -> MockUpworkProvider:
    return MockUpworkProvider(settings.fixtures_dir)


def test_sync_populates_all_tables(db):
    db.add(SavedSearch(name="all", query="", active=True))
    db.commit()

    run = run_sync(db, make_provider())

    assert run.status == "success", run.error
    assert db.query(Job).count() == 20
    assert db.query(Profile).count() == 1
    assert db.query(Contract).count() == 6
    job = db.query(Job).filter(Job.id == "mock~0101").one()
    assert job.client is not None
    assert job.client.payment_verified is True


def test_resync_is_idempotent(db):
    db.add(SavedSearch(name="all", query="", active=True))
    db.commit()

    run_sync(db, make_provider())
    first_count = db.query(Job).count()
    run2 = run_sync(db, make_provider())

    assert run2.status == "success"
    assert db.query(Job).count() == first_count
    assert run2.stats["jobs_updated"] == first_count
    assert run2.stats["jobs_created"] == 0


def test_search_query_filters_jobs(db):
    db.add(SavedSearch(name="python only", query="fastapi", active=True))
    db.commit()

    run = run_sync(db, make_provider())

    assert run.status == "success"
    count = db.query(Job).count()
    assert 0 < count < 20


def test_provider_failure_recorded_on_run(db):
    class BrokenProvider:
        def search_jobs(self, query, filters=None):
            raise RuntimeError("boom")

        def get_profile(self):
            return None

        def get_contracts(self):
            return []

    db.add(SavedSearch(name="all", query="", active=True))
    db.commit()

    run = run_sync(db, BrokenProvider())

    assert run.status == "error"
    assert "boom" in run.error
