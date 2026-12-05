"""Public Jobicy remote-jobs API adapter.

This adapter uses only the public endpoint (no API key). It preserves the
Jobicy listing URL and source attribution. It does not claim that a remote
listing is open to South African applicants unless Jobicy's jobGeo says so.
"""
from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API_URL = "https://jobicy.com/api/jobs"
SOURCE_NAME = "Jobicy"
USER_AGENT = "CareerIntelligence/0.1 (+https://github.com/blvssng/Career-Intelligence-Tool)"


class JobicyError(RuntimeError):
    """Raised when Jobicy cannot return a valid feed."""


def _request_json(url: str, timeout: int = 25) -> dict[str, Any]:
    request = Request(url, headers={"Accept": "application/json", "User-Agent": USER_AGENT})
    try:
        with urlopen(request, timeout=timeout) as response:
            status = getattr(response, "status", 200)
            if status != 200:
                raise JobicyError(f"Jobicy returned HTTP {status}")
            payload = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise JobicyError(f"Unable to retrieve Jobicy feed: {exc}") from exc
    if not isinstance(payload, dict) or payload.get("success") is False:
        raise JobicyError("Jobicy returned an invalid or unsuccessful response")
    if not isinstance(payload.get("jobs", []), list):
        raise JobicyError("Jobicy response did not contain a jobs list")
    return payload


def fetch_jobs(
    count: int = 100,
    geo: str | None = None,
    industry: str | None = None,
    tag: str | None = None,
    max_pages: int = 1,
    pause_seconds: float = 1.1,
) -> list[dict[str, Any]]:
    """Fetch up to max_pages of public Jobicy listings.

    Jobicy's public feed contains remote vacancies only, normally within a
    seven-day publication window. The API requires the same filters/order on
    every cursor page. The adapter defaults to a broad feed so we do not
    accidentally exclude data-career roles by relying on Jobicy categories.
    """
    if not 1 <= count <= 100:
        raise ValueError("count must be between 1 and 100")
    if max_pages < 1:
        raise ValueError("max_pages must be at least 1")

    params: dict[str, str] = {"count": str(count), "order": "newest"}
    if geo:
        params["geo"] = geo
    if industry:
        params["industry"] = industry
    if tag:
        params["tag"] = tag

    collected: dict[str, dict[str, Any]] = {}
    cursor: str | None = None
    for page in range(max_pages):
        page_params = dict(params)
        if cursor:
            page_params["cursor"] = cursor
        payload = _request_json(f"{API_URL}?{urlencode(page_params)}")
        for job in payload.get("jobs", []):
            if isinstance(job, dict) and job.get("id") is not None:
                collected[str(job["id"])] = job
        cursor = payload.get("nextCursor")
        if not cursor or not payload.get("hasMore", False):
            break
        if page + 1 < max_pages:
            time.sleep(max(0.0, pause_seconds))
    return list(collected.values())


def normalise_job(job: dict[str, Any], retrieved_at: datetime | None = None) -> dict[str, Any]:
    """Map a Jobicy listing into the first canonical ingestion shape."""
    retrieved = retrieved_at or datetime.now(timezone.utc)
    job_id = job.get("id")
    title = str(job.get("jobTitle") or "").strip()
    company = str(job.get("companyName") or "").strip()
    description = str(job.get("jobDescription") or job.get("jobExcerpt") or "").strip()
    location = str(job.get("jobGeo") or "").strip()
    source_url = str(job.get("url") or "").strip()

    if job_id is None or not title or not company or not source_url:
        raise ValueError("Jobicy record is missing a required id, title, company or source URL")

    # Jobicy is a remote-only source. jobGeo is an eligibility/location label,
    # not necessarily the employer's headquarters or a physical work location.
    geo_lower = location.casefold().strip()
    country_aliases = {
        "united states": "US", "usa": "US", "us": "US",
        "united kingdom": "GB", "uk": "GB", "great britain": "GB",
        "canada": "CA", "australia": "AU", "new zealand": "NZ",
        "south africa": "ZA", "germany": "DE", "france": "FR",
        "ireland": "IE", "netherlands": "NL", "spain": "ES",
        "portugal": "PT", "poland": "PL", "india": "IN",
        "singapore": "SG", "switzerland": "CH",
    }
    region_labels = {
        "europe", "emea", "apac", "asia pacific", "north america",
        "latin america", "latam", "africa", "middle east",
    }
    if geo_lower in {"anywhere", "worldwide", "global", "world"}:
        work_arrangement, remote_scope = "remote", "worldwide"
        eligible_countries: list[str] = []
    elif geo_lower in country_aliases:
        work_arrangement, remote_scope = "remote", "country"
        eligible_countries = [country_aliases[geo_lower]]
    elif geo_lower in region_labels:
        work_arrangement, remote_scope = "remote", "region"
        eligible_countries = []
    else:
        # Do not guess whether unfamiliar free text names a country or region.
        work_arrangement, remote_scope = "remote", "unspecified"
        eligible_countries = []

    return {
        "source_name": SOURCE_NAME,
        "source_external_id": str(job_id),
        "title": title,
        "company": company,
        "description": description,
        "location_text": location or None,
        "work_arrangement": work_arrangement,
        "remote_scope": remote_scope,
        "eligible_country_codes": eligible_countries,
        "employment_type": job.get("jobType") or [],
        "experience_level": job.get("jobLevel") or "unspecified",
        "salary_min": job.get("salaryMin"),
        "salary_max": job.get("salaryMax"),
        "salary_currency": job.get("salaryCurrency"),
        "posted_at": job.get("pubDate"),
        "expires_at": job.get("expiryDate"),
        "source_url": source_url,
        "retrieved_at": retrieved.isoformat(),
        "attribution": "Source: Jobicy",
        "raw_payload": job,
    }


def main() -> int:
    count = int(os.getenv("JOBICY_PAGE_SIZE", "100"))
    pages = int(os.getenv("JOBICY_MAX_PAGES", "1"))
    jobs = fetch_jobs(count=count, max_pages=pages)
    retrieved = datetime.now(timezone.utc)
    normalised = [normalise_job(job, retrieved) for job in jobs]
    output = {
        "source": SOURCE_NAME,
        "retrieved_at": retrieved.isoformat(),
        "records_fetched": len(jobs),
        "jobs": normalised,
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
