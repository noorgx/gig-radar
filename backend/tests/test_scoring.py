from app.models import Job, JobClient, ScoringRule
from app.services.scoring import job_to_facts, rule_matches, score_job


def make_job(**overrides) -> Job:
    client = JobClient(
        country="United States",
        total_spent=25000,
        total_hires=12,
        payment_verified=True,
        avg_rating=4.8,
        reviews_count=10,
    )
    job = Job(
        id="j1",
        title="FastAPI backend developer",
        description="x" * 600,
        job_type="hourly",
        hourly_min=40,
        hourly_max=60,
        skills=["Python", "FastAPI"],
        experience_level="Expert",
        proposals_count=5,
    )
    job.client = client
    for key, value in overrides.items():
        setattr(job, key, value)
    return job


def test_operators():
    facts = job_to_facts(make_job())
    assert rule_matches(facts, "client.payment_verified", "eq", True)
    assert rule_matches(facts, "client.total_spent", "gt", 10000)
    assert rule_matches(facts, "client.avg_rating", "gte", 4.5)
    assert rule_matches(facts, "proposals_count", "lt", 10)
    assert rule_matches(facts, "hourly_max", "gte", 40)
    assert rule_matches(facts, "description_length", "gt", 500)
    assert rule_matches(facts, "skills", "contains", "python")
    assert not rule_matches(facts, "skills", "contains", "wordpress")
    assert rule_matches(facts, "title", "contains", "fastapi")
    assert rule_matches(facts, "skills", "not_contains", "php")
    assert rule_matches(facts, "experience_level", "in", ["Expert", "Intermediate"])
    assert rule_matches(facts, "job_type", "ne", "fixed")


def test_missing_field_never_matches_or_raises():
    facts = job_to_facts(make_job(budget=None))
    assert not rule_matches(facts, "budget", "gte", 1000)
    assert not rule_matches(facts, "does.not.exist", "eq", 1)
    assert not rule_matches(facts, "client.avg_rating", "bogus_op", 1)


def test_score_job_sums_matching_weights():
    job = make_job()
    rules = [
        ScoringRule(id=1, name="verified", field="client.payment_verified", operator="eq", value=True, weight=20),
        ScoringRule(id=2, name="rate", field="hourly_max", operator="gte", value=40, weight=15),
        ScoringRule(id=3, name="no match", field="budget", operator="gte", value=1000, weight=10),
    ]
    score, breakdown = score_job(job, rules)
    assert score == 35
    assert [b["matched"] for b in breakdown] == [True, True, False]
