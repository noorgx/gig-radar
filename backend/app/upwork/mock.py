"""Mock provider serving realistic fixture data.

Lets the whole app run end-to-end before an Upwork API key is approved.
Activated with UPWORK_MOCK=true (the default).
"""

import json
from pathlib import Path


class MockUpworkProvider:
    def __init__(self, fixtures_dir: str):
        self.fixtures_dir = Path(fixtures_dir)

    def _load(self, name: str):
        path = self.fixtures_dir / name
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    def search_jobs(self, query: str, filters: dict | None = None) -> list[dict]:
        jobs = self._load("jobs.json")
        filters = filters or {}

        terms = [t for t in query.lower().split() if t]
        if terms:
            def matches(job: dict) -> bool:
                haystack = " ".join(
                    [job.get("title", ""), job.get("description", ""), " ".join(job.get("skills", []))]
                ).lower()
                return any(t in haystack for t in terms)

            jobs = [j for j in jobs if matches(j)]

        if filters.get("job_type"):
            jobs = [j for j in jobs if j.get("job_type") == filters["job_type"]]
        if filters.get("budget_min") is not None:
            jobs = [
                j for j in jobs
                if (j.get("budget") or j.get("hourly_max") or 0) >= float(filters["budget_min"])
            ]
        return jobs

    def get_profile(self) -> dict | None:
        return self._load("profile.json")

    def get_contracts(self) -> list[dict]:
        return self._load("contracts.json")
