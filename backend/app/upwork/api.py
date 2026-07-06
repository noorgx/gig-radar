"""Real Upwork provider: OAuth2 authorization-code flow + GraphQL client.

Activated when UPWORK_MOCK=false and client credentials are configured.
Tokens are persisted in the oauth_tokens table and refreshed automatically.
"""

import logging
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import httpx

from app.config import settings
from app.db import SessionLocal
from app.models import OAuthToken
from app.upwork import queries

logger = logging.getLogger(__name__)

# Single-user local app: pending OAuth states kept in memory.
_pending_states: set[str] = set()


class NotConnectedError(Exception):
    """Raised when the real provider is used without a stored OAuth token."""


def build_authorize_url() -> str:
    state = secrets.token_urlsafe(24)
    _pending_states.add(state)
    params = {
        "response_type": "code",
        "client_id": settings.upwork_client_id,
        "redirect_uri": settings.upwork_redirect_uri,
        "state": state,
    }
    return f"{settings.upwork_authorize_url}?{urlencode(params)}"


def is_valid_state(state: str | None) -> bool:
    if state in _pending_states:
        _pending_states.discard(state)
        return True
    return False


def _save_token(payload: dict) -> None:
    with SessionLocal() as db:
        token = db.query(OAuthToken).first()
        if token is None:
            token = OAuthToken(access_token="")
            db.add(token)
        token.access_token = payload["access_token"]
        token.refresh_token = payload.get("refresh_token") or token.refresh_token
        token.token_type = payload.get("token_type", "Bearer")
        expires_in = payload.get("expires_in")
        token.expires_at = (
            datetime.now(timezone.utc) + timedelta(seconds=int(expires_in)) if expires_in else None
        )
        db.commit()


def exchange_code(code: str) -> None:
    response = httpx.post(
        settings.upwork_token_url,
        data={
            "grant_type": "authorization_code",
            "code": code,
            "client_id": settings.upwork_client_id,
            "client_secret": settings.upwork_client_secret,
            "redirect_uri": settings.upwork_redirect_uri,
        },
        timeout=30,
    )
    response.raise_for_status()
    _save_token(response.json())


def has_token() -> bool:
    with SessionLocal() as db:
        return db.query(OAuthToken).first() is not None


def _refresh_token(refresh_token: str) -> None:
    response = httpx.post(
        settings.upwork_token_url,
        data={
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
            "client_id": settings.upwork_client_id,
            "client_secret": settings.upwork_client_secret,
        },
        timeout=30,
    )
    response.raise_for_status()
    _save_token(response.json())


def _current_access_token() -> str:
    with SessionLocal() as db:
        token = db.query(OAuthToken).first()
        if token is None:
            raise NotConnectedError("Not connected to Upwork — complete the OAuth flow in Settings.")
        if token.expires_at is not None:
            expires_at = token.expires_at
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=timezone.utc)
            if expires_at <= datetime.now(timezone.utc) + timedelta(minutes=2) and token.refresh_token:
                refresh = token.refresh_token
                db.close()
                _refresh_token(refresh)
                with SessionLocal() as db2:
                    return db2.query(OAuthToken).first().access_token
        return token.access_token


class UpworkApiProvider:
    def _graphql(self, query: str, variables: dict | None = None) -> dict:
        access_token = _current_access_token()
        response = httpx.post(
            settings.upwork_graphql_url,
            json={"query": query, "variables": variables or {}},
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=60,
        )
        if response.status_code == 401:
            # One retry after forced refresh, then give up with a clear message.
            with SessionLocal() as db:
                token = db.query(OAuthToken).first()
                if token and token.refresh_token:
                    _refresh_token(token.refresh_token)
                    return self._graphql_no_retry(query, variables)
            raise NotConnectedError("Upwork rejected the token — reconnect in Settings.")
        response.raise_for_status()
        body = response.json()
        if body.get("errors"):
            raise RuntimeError(f"Upwork GraphQL errors: {body['errors']}")
        return body["data"]

    def _graphql_no_retry(self, query: str, variables: dict | None) -> dict:
        access_token = _current_access_token()
        response = httpx.post(
            settings.upwork_graphql_url,
            json={"query": query, "variables": variables or {}},
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=60,
        )
        response.raise_for_status()
        body = response.json()
        if body.get("errors"):
            raise RuntimeError(f"Upwork GraphQL errors: {body['errors']}")
        return body["data"]

    # ---- mapping helpers -------------------------------------------------

    @staticmethod
    def _num(node: dict | None, key: str = "rawValue") -> float | None:
        if not isinstance(node, dict):
            return None
        try:
            return float(node.get(key)) if node.get(key) is not None else None
        except (TypeError, ValueError):
            return None

    def _map_job(self, node: dict) -> dict:
        client = node.get("client") or {}
        location = client.get("location") or {}
        contract_type = ((node.get("job") or {}).get("contractTerms") or {}).get("contractType")
        job_type = None
        if contract_type:
            job_type = "hourly" if "hourly" in str(contract_type).lower() else "fixed"

        return {
            "id": node.get("id") or node.get("ciphertext"),
            "title": node.get("title") or "",
            "description": node.get("description") or "",
            "job_type": job_type,
            "budget": self._num(node.get("amount")),
            "hourly_min": self._num(node.get("hourlyBudgetMin")),
            "hourly_max": self._num(node.get("hourlyBudgetMax")),
            "currency": (node.get("amount") or {}).get("currency"),
            "skills": [s.get("name") for s in node.get("skills") or [] if s.get("name")],
            "category": node.get("category"),
            "subcategory": node.get("subcategory"),
            "experience_level": node.get("experienceLevel"),
            "duration": node.get("duration"),
            "workload": node.get("engagement"),
            "proposals_count": node.get("totalApplicants"),
            "posted_at": node.get("publishedDateTime") or node.get("createdDateTime"),
            "url": f"https://www.upwork.com/jobs/{node.get('ciphertext')}" if node.get("ciphertext") else None,
            "client": {
                "country": location.get("country"),
                "city": location.get("city"),
                "total_spent": self._num(client.get("totalSpent")),
                "total_hires": client.get("totalHires"),
                "total_posted_jobs": client.get("totalPostedJobs"),
                "payment_verified": str(client.get("verificationStatus") or "").upper() == "VERIFIED",
                "avg_rating": client.get("totalFeedback"),
                "reviews_count": client.get("totalReviews"),
            },
            "raw": node,
        }

    # ---- provider interface ----------------------------------------------

    def search_jobs(self, query: str, filters: dict | None = None) -> list[dict]:
        jobs: list[dict] = []
        after: str | None = None
        page_size = settings.jobs_page_size
        while True:
            data = self._graphql(queries.JOB_SEARCH, {"query": query or None, "first": page_size, "after": after})
            result = data.get("marketplaceJobPostingsSearch") or {}
            for edge in result.get("edges") or []:
                node = edge.get("node") or {}
                mapped = self._map_job(node)
                if mapped["id"]:
                    jobs.append(mapped)
            page_info = result.get("pageInfo") or {}
            if not page_info.get("hasNextPage") or page_info.get("endCursor") is None:
                break
            after = page_info["endCursor"]
        return jobs

    def get_profile(self) -> dict | None:
        data = self._graphql(queries.MY_PROFILE)
        user = data.get("user") or {}
        fp = user.get("freelancerProfile") or {}
        if not user:
            return None
        return {
            "id": str(user.get("id") or user.get("nid") or "me"),
            "full_name": fp.get("fullName") or user.get("name"),
            "title": fp.get("title"),
            "description": fp.get("description"),
            "hourly_rate": self._num(fp.get("hourlyRate")),
            "skills": [s.get("name") for s in fp.get("skills") or [] if s.get("name")],
            "total_earnings": fp.get("totalEarnings"),
            "job_success_score": fp.get("jobSuccessScore"),
            "raw": user,
        }

    def get_contracts(self) -> list[dict]:
        contracts: list[dict] = []
        after: str | None = None
        while True:
            data = self._graphql(queries.MY_CONTRACTS, {"first": settings.jobs_page_size, "after": after})
            result = data.get("contractSearch") or {}
            for edge in result.get("edges") or []:
                node = edge.get("node") or {}
                contracts.append(
                    {
                        "id": str(node.get("id")),
                        "title": node.get("title"),
                        "status": (node.get("status") or "").lower() or None,
                        "client_name": (node.get("client") or {}).get("name"),
                        "contract_type": (node.get("contractType") or "").lower() or None,
                        "rate": self._num(node.get("hourlyChargeRate")),
                        "budget": self._num(node.get("budget")),
                        "started_at": node.get("startDateTime"),
                        "ended_at": node.get("endDateTime"),
                        "total_charged": self._num(node.get("totalCharge")),
                        "raw": node,
                    }
                )
            page_info = result.get("pageInfo") or {}
            if not page_info.get("hasNextPage") or page_info.get("endCursor") is None:
                break
            after = page_info["endCursor"]
        return contracts
