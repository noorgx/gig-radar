"""Provider contract shared by the mock and the real Upwork API client.

All providers return plain dicts in the normalized shape below; the sync
service persists them without knowing which provider produced them.

Normalized job:
    {
        "id": str, "title": str, "description": str,
        "job_type": "hourly" | "fixed",
        "budget": float | None, "hourly_min": float | None, "hourly_max": float | None,
        "currency": str | None, "skills": list[str],
        "category": str | None, "subcategory": str | None,
        "experience_level": str | None, "duration": str | None, "workload": str | None,
        "proposals_count": int | None, "posted_at": ISO-8601 str | None, "url": str | None,
        "client": {
            "country", "city", "total_spent", "total_hires", "total_posted_jobs",
            "payment_verified", "avg_rating", "reviews_count",
        },
        "raw": dict,
    }
"""

from typing import Protocol


class UpworkProvider(Protocol):
    def search_jobs(self, query: str, filters: dict | None = None) -> list[dict]: ...

    def get_profile(self) -> dict | None: ...

    def get_contracts(self) -> list[dict]: ...
