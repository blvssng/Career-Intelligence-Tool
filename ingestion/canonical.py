"""Canonical validation and normalisation for source-adapter job records.

This module does not fetch jobs or write to a database. It converts the
first-stage records emitted by source adapters into a consistent shape that
can be persisted later. Unknown eligibility and employment values stay
explicitly unknown rather than being guessed.
"""
from __future__ import annotations

import hashlib
import re
from datetime import date, datetime, timezone
from typing import Any
from urllib.parse import urlsplit, urlunsplit

WORK_ARRANGEMENTS = {"onsite", "hybrid", "remote", "unspecified"}
REMOTE_SCOPES = {"worldwide", "country", "region", "listed_countries", "unspecified"}
EMPLOYMENT_TYPES = {
    "permanent", "contract", "temporary", "internship", "graduate",
    "part_time", "freelance", "unspecified",
}
EXPERIENCE_LEVELS = {
    "graduate", "internship", "entry", "junior", "associate",
    "intermediate", "senior", "lead", "principal", "manager", "unspecified",
}
COUNTRY_CODE_RE = re.compile(r"^[A-Z]{2}$")


class JobRecordError(ValueError):
    """Raised when a source record cannot safely enter canonical processing."""


def _text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list, tuple, set)):
        return ""
    return str(value).strip()


def _slug(value: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "_", _text(value).casefold()).strip("_")


def _date_value(value: Any, field: str, *, optional: bool = True) -> str | None:
    if value is None or value == "":
        if optional:
            return None
        raise JobRecordError(f"{field} is required")
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, date):
        return value.isoformat()
    else:
        raw = _text(value)
        try:
            parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            try:
                return date.fromisoformat(raw).isoformat()
            except ValueError as exc:
                raise JobRecordError(f"{field} must be an ISO date or timestamp") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc).isoformat()


def _url(value: Any) -> str:
    raw = _text(value)
    parts = urlsplit(raw)
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        raise JobRecordError("source_url must be an absolute HTTP or HTTPS URL")
    host = parts.hostname.lower()
    if parts.port:
        host = f"{host}:{parts.port}"
    return urlunsplit((parts.scheme.lower(), host, parts.path or "/", parts.query, ""))


def _employment_type(value: Any) -> str:
    candidates = value if isinstance(value, (list, tuple, set)) else [value]
    normalised = {_slug(item) for item in candidates}
    mapping = {
        "full_time": "permanent", "fulltime": "permanent", "permanent": "permanent",
        "part_time": "part_time", "parttime": "part_time",
        "contract": "contract", "contractor": "contract",
        "temporary": "temporary", "temp": "temporary",
        "internship": "internship", "intern": "internship",
        "graduate": "graduate", "graduate_program": "graduate",
        "freelance": "freelance", "freelancer": "freelance",
    }
    mapped = {mapping[item] for item in normalised if item in mapping}
    # Conflicting multi-type source values cannot safely be reduced to one.
    return next(iter(mapped)) if len(mapped) == 1 else "unspecified"


def _experience_level(value: Any) -> str:
    token = _slug(value)
    aliases = {
        "entry_level": "entry", "entrylevel": "entry", "early_career": "entry",
        "mid": "intermediate", "mid_level": "intermediate", "midlevel": "intermediate",
        "experienced": "senior", "sr": "senior", "jr": "junior",
        "intern": "internship", "internship": "internship",
        "graduate": "graduate", "new_grad": "graduate",
        "staff": "principal", "head": "lead",
    }
    token = aliases.get(token, token)
    return token if token in EXPERIENCE_LEVELS else "unspecified"


def _fingerprint(company: str, title: str, location: str) -> str | None:
    # This is a candidate for cross-source review, not proof of duplication.
    if not company or not title or not location:
        return None
    basis = "|".join(_slug(part) for part in (company, title, location))
    return hashlib.sha256(basis.encode("utf-8")).hexdigest()


def normalise_job_record(record: dict[str, Any]) -> dict[str, Any]:
    """Validate and standardise one already-adapted source record.

    The returned mapping is database-oriented but does not write to storage.
    A content fingerprint is a review hint only; callers must not silently
    merge records on that basis.
    """
    if not isinstance(record, dict):
        raise JobRecordError("job record must be an object")

    source_name = _text(record.get("source_name"))
    external_id = _text(record.get("source_external_id"))
    title = _text(record.get("title"))
    company = _text(record.get("company"))
    source_url = _url(record.get("source_url"))
    if not source_name:
        raise JobRecordError("source_name is required")
    if not external_id:
        raise JobRecordError("source_external_id is required")
    if not title:
        raise JobRecordError("title is required")
    if not company:
        raise JobRecordError("company is required")

    retrieved_at = _date_value(record.get("retrieved_at"), "retrieved_at", optional=False)
    posted_at = _date_value(record.get("posted_at"), "posted_at")
    expires_at = _date_value(record.get("expires_at"), "expires_at")
    if posted_at and expires_at and expires_at < posted_at:
        raise JobRecordError("expires_at cannot be earlier than posted_at")

    arrangement = _slug(record.get("work_arrangement")) or "unspecified"
    if arrangement not in WORK_ARRANGEMENTS:
        arrangement = "unspecified"
    remote_scope = _slug(record.get("remote_scope")) or "unspecified"
    if remote_scope not in REMOTE_SCOPES:
        remote_scope = "unspecified"
    if arrangement != "remote":
        remote_scope = "unspecified"

    country_code = _text(record.get("country_code")).upper() or None
    if country_code and not COUNTRY_CODE_RE.fullmatch(country_code):
        raise JobRecordError("country_code must be a two-letter ISO-style code")

    relocation = record.get("relocation_required")
    if relocation is not None and not isinstance(relocation, bool):
        raise JobRecordError("relocation_required must be true, false or null")

    eligible = record.get("eligible_country_codes") or []
    if not isinstance(eligible, (list, tuple, set)):
        raise JobRecordError("eligible_country_codes must be a list")
    eligible_codes = sorted({_text(code).upper() for code in eligible if _text(code)})
    if any(not COUNTRY_CODE_RE.fullmatch(code) for code in eligible_codes):
        raise JobRecordError("eligible_country_codes must contain two-letter codes")

    location = _text(record.get("location_text")) or None
    fingerprint = _fingerprint(company, title, location or "")
    salary_min = record.get("salary_min")
    salary_max = record.get("salary_max")
    for field, value in (("salary_min", salary_min), ("salary_max", salary_max)):
        if value is not None:
            try:
                numeric = float(value)
            except (TypeError, ValueError) as exc:
                raise JobRecordError(f"{field} must be numeric") from exc
            if numeric < 0:
                raise JobRecordError(f"{field} cannot be negative")
    if salary_min is not None and salary_max is not None and float(salary_max) < float(salary_min):
        raise JobRecordError("salary_max cannot be lower than salary_min")

    return {
        "source_name": source_name,
        "source_external_id": external_id,
        "title": title,
        "normalized_title": _slug(title),
        "company": company,
        "normalized_company": _slug(company),
        "description": _text(record.get("description")),
        "location_text": location,
        "country_code": country_code,
        "work_arrangement": arrangement,
        "remote_scope": remote_scope,
        "eligible_country_codes": eligible_codes,
        "relocation_required": relocation,
        "work_authorisation_notes": _text(record.get("work_authorisation_notes")) or None,
        "employment_type": _employment_type(record.get("employment_type")),
        "experience_level": _experience_level(record.get("experience_level")),
        "salary_min": float(salary_min) if salary_min is not None else None,
        "salary_max": float(salary_max) if salary_max is not None else None,
        "salary_currency": _text(record.get("salary_currency")).upper() or None,
        "salary_text": _text(record.get("salary_text")) or None,
        "posted_at": posted_at,
        "expires_at": expires_at,
        "source_url": source_url,
        "canonical_url": source_url,
        "retrieved_at": retrieved_at,
        "attribution": _text(record.get("attribution")) or source_name,
        "content_fingerprint": fingerprint,
        "fingerprint_review_required": fingerprint is not None,
        "raw_payload": record.get("raw_payload") if isinstance(record.get("raw_payload"), dict) else {},
    }
