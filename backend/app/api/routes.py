from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from fastapi.responses import RedirectResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app import schemas
from app.config import settings
from app.db import SessionLocal, get_db
from app.models import Contract, Job, Profile, SavedSearch, ScoringRule, SyncRun
from app.services.scoring import OPERATORS, get_active_rules, score_job
from app.services.sync import run_sync
from app.upwork import api as upwork_oauth
from app.upwork.factory import get_provider

router = APIRouter(prefix="/api")


# ---- jobs -----------------------------------------------------------------


def _job_out(job: Job, rules) -> schemas.JobOut:
    score, breakdown = score_job(job, rules)
    out = schemas.JobOut.model_validate(job)
    out.score = score
    out.breakdown = [schemas.RuleResult(**item) for item in breakdown]
    return out


@router.get("/jobs", response_model=schemas.JobListOut)
def list_jobs(
    q: str | None = None,
    search_id: int | None = None,
    job_type: str | None = None,
    min_score: int | None = None,
    sort: str = Query("score", pattern="^(score|posted_at)$"),
    limit: int = Query(None),
    offset: int = 0,
    db: Session = Depends(get_db),
):
    limit = limit or settings.jobs_page_size
    query = db.query(Job).options(joinedload(Job.client))
    if q:
        like = f"%{q}%"
        query = query.filter(or_(Job.title.ilike(like), Job.description.ilike(like)))
    if search_id is not None:
        query = query.filter(Job.source_search_id == search_id)
    if job_type:
        query = query.filter(Job.job_type == job_type)

    jobs = query.all()
    rules = get_active_rules(db)
    outs = [_job_out(job, rules) for job in jobs]

    if min_score is not None:
        outs = [o for o in outs if o.score >= min_score]
    if sort == "score":
        outs.sort(key=lambda o: (o.score, o.posted_at or o.first_seen_at), reverse=True)
    else:
        outs.sort(key=lambda o: o.posted_at or o.first_seen_at, reverse=True)

    total = len(outs)
    return schemas.JobListOut(total=total, items=outs[offset : offset + limit])


@router.get("/jobs/{job_id}", response_model=schemas.JobOut)
def get_job(job_id: str, db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(404, "Job not found")
    return _job_out(job, get_active_rules(db))


# ---- profile & contracts ----------------------------------------------------


@router.get("/profile", response_model=schemas.ProfileOut | None)
def get_profile(db: Session = Depends(get_db)):
    return db.query(Profile).order_by(Profile.synced_at.desc()).first()


@router.get("/contracts", response_model=list[schemas.ContractOut])
def list_contracts(db: Session = Depends(get_db)):
    return db.query(Contract).order_by(Contract.started_at.desc().nullslast()).all()


# ---- sync -------------------------------------------------------------------


def _sync_task(run_id: int) -> None:
    with SessionLocal() as db:
        run = db.get(SyncRun, run_id)
        run_sync(db, get_provider(), run=run)


@router.post("/sync", response_model=schemas.SyncRunOut, status_code=202)
def trigger_sync(background: BackgroundTasks, db: Session = Depends(get_db)):
    latest = db.query(SyncRun).order_by(SyncRun.id.desc()).first()
    if latest and latest.status == "running":
        raise HTTPException(409, "A sync is already running")
    run = SyncRun(status="running")
    db.add(run)
    db.commit()
    db.refresh(run)
    background.add_task(_sync_task, run.id)
    return run


@router.get("/sync/runs", response_model=list[schemas.SyncRunOut])
def list_sync_runs(limit: int = 20, db: Session = Depends(get_db)):
    return db.query(SyncRun).order_by(SyncRun.id.desc()).limit(limit).all()


@router.get("/sync/latest", response_model=schemas.SyncRunOut | None)
def latest_sync_run(db: Session = Depends(get_db)):
    return db.query(SyncRun).order_by(SyncRun.id.desc()).first()


# ---- saved searches ---------------------------------------------------------


@router.get("/searches", response_model=list[schemas.SavedSearchOut])
def list_searches(db: Session = Depends(get_db)):
    return db.query(SavedSearch).order_by(SavedSearch.id).all()


@router.post("/searches", response_model=schemas.SavedSearchOut, status_code=201)
def create_search(body: schemas.SavedSearchIn, db: Session = Depends(get_db)):
    search = SavedSearch(**body.model_dump())
    db.add(search)
    db.commit()
    db.refresh(search)
    return search


@router.put("/searches/{search_id}", response_model=schemas.SavedSearchOut)
def update_search(search_id: int, body: schemas.SavedSearchIn, db: Session = Depends(get_db)):
    search = db.get(SavedSearch, search_id)
    if search is None:
        raise HTTPException(404, "Search not found")
    for key, value in body.model_dump().items():
        setattr(search, key, value)
    db.commit()
    db.refresh(search)
    return search


@router.delete("/searches/{search_id}", status_code=204)
def delete_search(search_id: int, db: Session = Depends(get_db)):
    search = db.get(SavedSearch, search_id)
    if search is None:
        raise HTTPException(404, "Search not found")
    db.delete(search)
    db.commit()


# ---- scoring rules ----------------------------------------------------------


def _validate_rule(body: schemas.RuleIn) -> None:
    if body.operator not in OPERATORS:
        raise HTTPException(422, f"Unknown operator '{body.operator}'. Allowed: {sorted(OPERATORS)}")


@router.get("/rules", response_model=list[schemas.RuleOut])
def list_rules(db: Session = Depends(get_db)):
    return db.query(ScoringRule).order_by(ScoringRule.id).all()


@router.post("/rules", response_model=schemas.RuleOut, status_code=201)
def create_rule(body: schemas.RuleIn, db: Session = Depends(get_db)):
    _validate_rule(body)
    rule = ScoringRule(**body.model_dump())
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


@router.put("/rules/{rule_id}", response_model=schemas.RuleOut)
def update_rule(rule_id: int, body: schemas.RuleIn, db: Session = Depends(get_db)):
    _validate_rule(body)
    rule = db.get(ScoringRule, rule_id)
    if rule is None:
        raise HTTPException(404, "Rule not found")
    for key, value in body.model_dump().items():
        setattr(rule, key, value)
    db.commit()
    db.refresh(rule)
    return rule


@router.delete("/rules/{rule_id}", status_code=204)
def delete_rule(rule_id: int, db: Session = Depends(get_db)):
    rule = db.get(ScoringRule, rule_id)
    if rule is None:
        raise HTTPException(404, "Rule not found")
    db.delete(rule)
    db.commit()


# ---- auth -------------------------------------------------------------------


@router.get("/auth/status", response_model=schemas.AuthStatusOut)
def auth_status():
    mode = "mock" if settings.upwork_mock else "api"
    has_credentials = bool(settings.upwork_client_id and settings.upwork_client_secret)
    connected = settings.upwork_mock or (has_credentials and upwork_oauth.has_token())
    return schemas.AuthStatusOut(mode=mode, has_credentials=has_credentials, connected=connected)


@router.get("/auth/login")
def auth_login():
    if settings.upwork_mock:
        raise HTTPException(400, "Running in mock mode — set UPWORK_MOCK=false first")
    if not (settings.upwork_client_id and settings.upwork_client_secret):
        raise HTTPException(400, "Upwork client credentials are not configured in .env")
    return RedirectResponse(upwork_oauth.build_authorize_url())


@router.get("/auth/callback")
def auth_callback(code: str | None = None, state: str | None = None, error: str | None = None):
    if error:
        raise HTTPException(400, f"Upwork authorization failed: {error}")
    if not code or not upwork_oauth.is_valid_state(state):
        raise HTTPException(400, "Invalid OAuth callback (missing code or bad state)")
    upwork_oauth.exchange_code(code)
    return RedirectResponse(f"{settings.frontend_url}/settings?connected=1")


# ---- health -----------------------------------------------------------------


@router.get("/health")
def health():
    return {"status": "ok", "mode": "mock" if settings.upwork_mock else "api"}
