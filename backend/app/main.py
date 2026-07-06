import json
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.config import settings
from app.db import Base, SessionLocal, engine
from app.models import SavedSearch, ScoringRule

logging.basicConfig(level=logging.INFO)


def seed_defaults() -> None:
    """Seed scoring rules and a default saved search on first run (empty tables only)."""
    with SessionLocal() as db:
        if db.query(ScoringRule).count() == 0:
            rules_path = Path(settings.default_rules_path)
            if rules_path.exists():
                for item in json.loads(rules_path.read_text(encoding="utf-8")):
                    db.add(ScoringRule(**item))
        if db.query(SavedSearch).count() == 0:
            db.add(SavedSearch(name=settings.default_search_name, query=settings.default_search_query))
        db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    seed_defaults()
    yield


app = FastAPI(title="Upwork Job Radar", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


def run() -> None:
    import uvicorn

    uvicorn.run("app.main:app", host=settings.app_host, port=settings.app_port, reload=True)


if __name__ == "__main__":
    run()
