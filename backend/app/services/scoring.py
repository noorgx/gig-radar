"""Rule-based job scoring.

score(job) = sum of weights of active rules whose predicate matches.
A rule on a missing/None field simply doesn't match — scoring never raises.
"""

from typing import Any

from sqlalchemy.orm import Session

from app.models import Job, ScoringRule

OPERATORS = {"eq", "ne", "gt", "gte", "lt", "lte", "contains", "not_contains", "in"}


def job_to_facts(job: Job) -> dict:
    """Flatten a Job row (and its client) into the dict rules evaluate against."""
    client = job.client
    return {
        "title": job.title,
        "description": job.description or "",
        "description_length": len(job.description or ""),
        "job_type": job.job_type,
        "budget": job.budget,
        "hourly_min": job.hourly_min,
        "hourly_max": job.hourly_max,
        "currency": job.currency,
        "skills": job.skills or [],
        "category": job.category,
        "subcategory": job.subcategory,
        "experience_level": job.experience_level,
        "duration": job.duration,
        "workload": job.workload,
        "proposals_count": job.proposals_count,
        "client": {
            "country": client.country if client else None,
            "city": client.city if client else None,
            "total_spent": client.total_spent if client else None,
            "total_hires": client.total_hires if client else None,
            "total_posted_jobs": client.total_posted_jobs if client else None,
            "payment_verified": client.payment_verified if client else None,
            "avg_rating": client.avg_rating if client else None,
            "reviews_count": client.reviews_count if client else None,
        },
    }


def _resolve(facts: dict, dot_path: str) -> Any:
    current: Any = facts
    for part in dot_path.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def _as_number(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def rule_matches(facts: dict, field: str, operator: str, value: Any) -> bool:
    actual = _resolve(facts, field)

    if operator == "eq":
        return actual is not None and actual == value
    if operator == "ne":
        return actual is not None and actual != value

    if operator in ("gt", "gte", "lt", "lte"):
        left, right = _as_number(actual), _as_number(value)
        if left is None or right is None:
            return False
        return {
            "gt": left > right,
            "gte": left >= right,
            "lt": left < right,
            "lte": left <= right,
        }[operator]

    if operator in ("contains", "not_contains"):
        if actual is None or value is None:
            return False
        needle = str(value).lower()
        if isinstance(actual, list):
            found = any(needle in str(item).lower() for item in actual)
        else:
            found = needle in str(actual).lower()
        return found if operator == "contains" else not found

    if operator == "in":
        if actual is None or not isinstance(value, list):
            return False
        return actual in value

    return False


def score_job(job: Job, rules: list[ScoringRule]) -> tuple[int, list[dict]]:
    facts = job_to_facts(job)
    total = 0
    breakdown = []
    for rule in rules:
        matched = rule_matches(facts, rule.field, rule.operator, rule.value)
        if matched:
            total += rule.weight
        breakdown.append(
            {"rule_id": rule.id, "name": rule.name, "matched": matched, "weight": rule.weight}
        )
    return total, breakdown


def get_active_rules(db: Session) -> list[ScoringRule]:
    return list(db.query(ScoringRule).filter(ScoringRule.active.is_(True)).order_by(ScoringRule.id))
