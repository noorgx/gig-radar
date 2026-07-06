from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, ConfigDict, field_serializer


class ApiModel(BaseModel):
    """DB datetimes are naive UTC (SQLite drops tzinfo); stamp them as UTC on the way
    out so clients never misparse them as local time."""

    @field_serializer("*", when_used="json")
    def _naive_datetimes_are_utc(self, value: Any, _info):
        if isinstance(value, datetime) and value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value


class ClientOut(ApiModel):
    model_config = ConfigDict(from_attributes=True)

    country: str | None = None
    city: str | None = None
    total_spent: float | None = None
    total_hires: int | None = None
    total_posted_jobs: int | None = None
    payment_verified: bool | None = None
    avg_rating: float | None = None
    reviews_count: int | None = None


class RuleResult(ApiModel):
    rule_id: int
    name: str
    matched: bool
    weight: int


class JobOut(ApiModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    description: str
    job_type: str | None = None
    budget: float | None = None
    hourly_min: float | None = None
    hourly_max: float | None = None
    currency: str | None = None
    skills: list[str] = []
    category: str | None = None
    subcategory: str | None = None
    experience_level: str | None = None
    duration: str | None = None
    workload: str | None = None
    proposals_count: int | None = None
    posted_at: datetime | None = None
    url: str | None = None
    first_seen_at: datetime
    last_seen_at: datetime
    client: ClientOut | None = None
    score: int = 0
    breakdown: list[RuleResult] = []


class JobListOut(ApiModel):
    total: int
    items: list[JobOut]


class ProfileOut(ApiModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    full_name: str | None = None
    title: str | None = None
    description: str | None = None
    hourly_rate: float | None = None
    skills: list[str] = []
    total_earnings: float | None = None
    job_success_score: float | None = None
    raw: dict | None = None
    synced_at: datetime


class ContractOut(ApiModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str | None = None
    status: str | None = None
    client_name: str | None = None
    contract_type: str | None = None
    rate: float | None = None
    budget: float | None = None
    started_at: datetime | None = None
    ended_at: datetime | None = None
    total_charged: float | None = None
    synced_at: datetime


class SavedSearchIn(ApiModel):
    name: str
    query: str = ""
    filters: dict | None = None
    active: bool = True


class SavedSearchOut(SavedSearchIn):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class RuleIn(ApiModel):
    name: str
    field: str
    operator: str
    value: Any = None
    weight: int = 0
    active: bool = True


class RuleOut(RuleIn):
    model_config = ConfigDict(from_attributes=True)

    id: int


class SyncRunOut(ApiModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    started_at: datetime
    finished_at: datetime | None = None
    status: str
    stats: dict | None = None
    error: str | None = None


class AuthStatusOut(ApiModel):
    mode: str  # "mock" | "api"
    has_credentials: bool
    connected: bool

