"""Jooble country-specific jobs API adapter.

Requires a free, country-specific API key. Keep the key in JOOBLE_API_KEY;
never commit it. The API URL is configurable because Jooble issues keys per
country domain (for example, South Africa, UK, Germany and US).
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin
from urllib.request import Request, urlopen

SOURCE_NAME = "Jooble"


class JoobleError(RuntimeError):
    """Raised when Jooble cannot return a valid response."""


def fetch_jobs(
    keywords: str,
    location: str,
    api_key: str | None = None,
    api_base_url: str | None = None,
    page: int = 1,
    results_per_page: int = 20,
    timeout: int = 30,
) -> dict[str, Any]:
    """Fetch one page of Jooble results for one country-specific API key."""
    key = api_key or os.getenv("JOOBLE_API_KEY")
    base = (api_base_url or os.getenv("JOOBLE_API_BASE_URL") or "https://za.jooble.org/api/").rstrip("/") + "/"
    if not key:
        raise JoobleError("Set JOOBLE_API_KEY; Jooble requires a country-specific API key.")
    if not keywords.strip() or not location.strip():
        raise ValueError("keywords and location are required")
    if page < 1 or not 1 <= results_per_page <= 100:
        raise ValueError("page must be >= 1 and results_per_page must be between 1 and 100")

    url = urljoin(base, key)
    body = json.dumps({
        "keywords": keywords,
        "location": location,
        "page": page,
        "ResultOnPage": results_per_page,
    }).encode("utf-8")
    request = Request(url, data=body, headers={
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "CareerIntelligence/0.1",
    }, method="POST")
    try:
        with urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise JoobleError(f"Unable to retrieve Jooble results: {exc}") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("jobs", []), list):
        raise JoobleError("Jooble returned an unexpected response structure")
    return payload


def normalise_job(job: dict[str, Any], retrieved_at: datetime | None = None) -> dict[str, Any]:
    """Map a Jooble result to the canonical first-stage ingestion shape."""
    title = str(job.get("title") or "").strip()
    company = str(job.get("company") or "").strip()
    link = str(job.get("link") or "").strip()
    if not title or not link:
        raise ValueError("Jooble record is missing a required title or link")

    location = str(job.get("location") or "").strip()
    snippet = str(job.get("snippet") or "").strip()
    updated = job.get("updated")
    salary = str(job.get("salary") or "").strip()
    retrieved = retrieved_at or datetime.now(timezone.utc)

    return {
        "source_name": SOURCE_NAME,
        "source_external_id": str(job.get("id") or link),
        "title": title,
        "company": company or "Unknown",
        "description": snippet,
        "location_text": location or None,
        "work_arrangement": "unspecified",
        "remote_scope": "unspecified",
        "eligible_country_codes": [],
        "employment_type": "unspecified",
        "experience_level": "unspecified",
        "salary_text": salary or None,
        "posted_at": updated or None,
        "source_url": link,
        "retrieved_at": retrieved.isoformat(),
        "attribution": "Source: Jooble",
        "raw_payload": job,
    }


def main() -> int:
    keywords = os.getenv("JOOBLE_KEYWORDS", "data analyst OR data engineer OR data scientist OR BI analyst")
    location = os.getenv("JOOBLE_LOCATION", "South Africa")
    payload = fetch_jobs(keywords=keywords, location=location)
    retrieved = datetime.now(timezone.utc)
    jobs = [normalise_job(job, retrieved) for job in payload.get("jobs", [])]
    print(json.dumps({
        "source": SOURCE_NAME,
        "query_location": location,
        "retrieved_at": retrieved.isoformat(),
        "total_count": payload.get("totalCount"),
        "records_fetched": len(jobs),
        "jobs": jobs,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
