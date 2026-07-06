"""Sync service: pull data from the active provider and persist it.

Pull-and-store only (no streaming): each run iterates active saved searches,
upserts jobs + their client snapshots, then refreshes profile and contracts.
Every run is recorded in sync_runs.
"""

import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models import Contract, Job, JobClient, Profile, SavedSearch, SyncRun, utcnow
from app.upwork.provider import UpworkProvider

logger = logging.getLogger(__name__)


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _upsert_client(db: Session, existing: JobClient | None, data: dict) -> JobClient:
    client = existing or JobClient()
    client.country = data.get("country")
    client.city = data.get("city")
    client.total_spent = data.get("total_spent")
    client.total_hires = data.get("total_hires")
    client.total_posted_jobs = data.get("total_posted_jobs")
    client.payment_verified = data.get("payment_verified")
    client.avg_rating = data.get("avg_rating")
    client.reviews_count = data.get("reviews_count")
    client.raw = data
    if existing is None:
        db.add(client)
        db.flush()
    return client


def upsert_job(db: Session, data: dict, source_search_id: int | None = None) -> tuple[Job, bool]:
    """Insert or update a job by its Upwork id. Returns (job, created)."""
    job = db.get(Job, data["id"])
    created = job is None
    if created:
        job = Job(id=data["id"])
        db.add(job)

    job.title = data.get("title") or ""
    job.description = data.get("description") or ""
    job.job_type = data.get("job_type")
    job.budget = data.get("budget")
    job.hourly_min = data.get("hourly_min")
    job.hourly_max = data.get("hourly_max")
    job.currency = data.get("currency")
    job.skills = data.get("skills") or []
    job.category = data.get("category")
    job.subcategory = data.get("subcategory")
    job.experience_level = data.get("experience_level")
    job.duration = data.get("duration")
    job.workload = data.get("workload")
    job.proposals_count = data.get("proposals_count")
    job.posted_at = _parse_dt(data.get("posted_at"))
    job.url = data.get("url")
    job.raw = data.get("raw") or data
    job.last_seen_at = utcnow()
    if source_search_id is not None:
        job.source_search_id = source_search_id

    client_data = data.get("client")
    if client_data:
        job.client = _upsert_client(db, job.client, client_data)

    return job, created


def upsert_profile(db: Session, data: dict) -> Profile:
    profile = db.get(Profile, data["id"])
    if profile is None:
        profile = Profile(id=data["id"])
        db.add(profile)
    profile.full_name = data.get("full_name")
    profile.title = data.get("title")
    profile.description = data.get("description")
    profile.hourly_rate = data.get("hourly_rate")
    profile.skills = data.get("skills") or []
    profile.total_earnings = data.get("total_earnings")
    profile.job_success_score = data.get("job_success_score")
    profile.raw = data.get("raw") or data
    profile.synced_at = utcnow()
    return profile


def upsert_contract(db: Session, data: dict) -> Contract:
    contract = db.get(Contract, data["id"])
    if contract is None:
        contract = Contract(id=data["id"])
        db.add(contract)
    contract.title = data.get("title")
    contract.status = data.get("status")
    contract.client_name = data.get("client_name")
    contract.contract_type = data.get("contract_type")
    contract.rate = data.get("rate")
    contract.budget = data.get("budget")
    contract.started_at = _parse_dt(data.get("started_at"))
    contract.ended_at = _parse_dt(data.get("ended_at"))
    contract.total_charged = data.get("total_charged")
    contract.raw = data.get("raw") or data
    contract.synced_at = utcnow()
    return contract


def run_sync(db: Session, provider: UpworkProvider, run: SyncRun | None = None) -> SyncRun:
    if run is None:
        run = SyncRun(status="running")
        db.add(run)
        db.commit()

    stats = {"searches": 0, "jobs_seen": 0, "jobs_created": 0, "jobs_updated": 0, "contracts": 0, "profile": False}
    try:
        searches = db.query(SavedSearch).filter(SavedSearch.active.is_(True)).all()
        for search in searches:
            stats["searches"] += 1
            for job_data in provider.search_jobs(search.query, search.filters):
                _, created = upsert_job(db, job_data, source_search_id=search.id)
                stats["jobs_seen"] += 1
                stats["jobs_created" if created else "jobs_updated"] += 1

        profile_data = provider.get_profile()
        if profile_data:
            upsert_profile(db, profile_data)
            stats["profile"] = True

        for contract_data in provider.get_contracts():
            upsert_contract(db, contract_data)
            stats["contracts"] += 1

        run.status = "success"
    except Exception as exc:  # noqa: BLE001 - any provider failure must land on the run record
        logger.exception("Sync failed")
        db.rollback()
        run = db.get(SyncRun, run.id)
        run.status = "error"
        run.error = str(exc)

    run.stats = stats
    run.finished_at = datetime.now(timezone.utc)
    db.commit()
    return run
