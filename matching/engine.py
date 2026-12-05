"""Explainable, deterministic candidate-to-vacancy matching.

Scores describe evidence fit, not hiring probability. Eligibility is evaluated
separately and unknown source information is never treated as permission.
"""
from __future__ import annotations

import re
from typing import Any

METHOD_VERSION = "1.0"
LEVELS = (
    "internship", "graduate", "entry", "junior", "associate",
    "intermediate", "senior", "lead", "principal", "manager",
)
LEVEL_ALIASES = {
    "intern": "internship", "internship": "internship",
    "graduate": "graduate", "new graduate": "graduate", "graduate programme": "graduate",
    "entry level": "entry", "entry-level": "entry", "early career": "entry",
    "junior": "junior", "jr": "junior", "associate": "associate",
    "mid level": "intermediate", "mid-level": "intermediate",
    "intermediate": "intermediate", "senior": "senior", "sr": "senior",
    "lead": "lead", "principal": "principal", "manager": "manager",
}


def _normalise_skill(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    return re.sub(r"[^a-z0-9+#.]+", " ", value.casefold()).strip()


def _strings(values: Any) -> list[str]:
    if not isinstance(values, (list, tuple, set)):
        return []
    result = []
    for item in values:
        value = item.get("name") if isinstance(item, dict) else item
        if isinstance(value, str) and value.strip():
            result.append(value.strip())
    return result


def infer_experience_level(job: dict[str, Any]) -> str:
    """Use explicit canonical level first; otherwise require a clear phrase."""
    explicit = job.get("experience_level")
    if isinstance(explicit, str):
        token = LEVEL_ALIASES.get(explicit.casefold().strip(), explicit.casefold().strip())
        if token in LEVELS and token != "unspecified":
            return token
    text = " ".join(str(job.get(key) or "") for key in ("title", "description"))
    text = text.casefold()
    found = set()
    for phrase, level in LEVEL_ALIASES.items():
        if re.search(r"(?<![a-z])" + re.escape(phrase) + r"(?![a-z])", text):
            found.add(level)
    return next(iter(found)) if len(found) == 1 else "unspecified"


def assess_eligibility(profile: dict[str, Any], job: dict[str, Any]) -> dict[str, str]:
    """Return a cautious geography/work-arrangement assessment, not legal advice."""
    country = str(profile.get("identity", {}).get("country_code") or "").upper()
    arrangement = str(job.get("work_arrangement") or "unspecified").casefold()
    scope = str(job.get("remote_scope") or "unspecified").casefold()
    eligible_codes = {
        str(code).upper() for code in (job.get("eligible_country_codes") or [])
        if isinstance(code, str)
    }
    job_country = str(job.get("country_code") or "").upper()

    if country and eligible_codes:
        if country in eligible_codes:
            return {"status": "possibly_eligible", "reason": "Candidate country is listed by the source; individual work authorisation is not verified."}
        return {"status": "ineligible", "reason": "Candidate country is not in the vacancy's explicit eligible-country list."}

    if arrangement == "remote":
        if scope == "worldwide":
            return {"status": "possibly_eligible", "reason": "Source describes worldwide remote geographic scope; individual work authorisation is not verified."}
        if scope == "listed_countries":
            return {"status": "unknown", "reason": "Remote role has a country-list scope, but no usable eligible-country list was supplied."}
        if scope in {"country", "region"}:
            return {"status": "unknown", "reason": "Remote role is geographically restricted; the source does not establish candidate eligibility."}
        return {"status": "unknown", "reason": "Remote is stated, but geographic eligibility is unspecified."}

    if arrangement in {"onsite", "hybrid"}:
        if country and job_country:
            if country == job_country:
                return {"status": "possibly_eligible", "reason": "Vacancy country matches the candidate country, but individual work authorisation is not verified."}
            if job.get("relocation_required") is False:
                return {"status": "ineligible", "reason": "Vacancy is in another country and relocation is explicitly unavailable."}
            return {"status": "unknown", "reason": "Vacancy is in another country; relocation and work authorisation are not confirmed."}
        return {"status": "unknown", "reason": "Location or candidate country is insufficiently specified."}

    return {"status": "unknown", "reason": "Work arrangement is unspecified."}


EUROPE_COUNTRY_CODES = {
    "AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR",
    "DE", "GR", "HU", "IS", "IE", "IT", "LV", "LI", "LT", "LU",
    "MT", "NL", "NO", "PL", "PT", "RO", "SK", "SI", "ES", "SE", "CH",
}


def market_priority(job: dict[str, Any]) -> dict[str, Any]:
    """Return a separate market grouping; this never changes eligibility or fit."""
    country = str(job.get("country_code") or "").upper()
    arrangement = str(job.get("work_arrangement") or "unspecified").casefold()
    location = str(job.get("location_text") or "").casefold()
    if country == "ZA":
        return {"label": "South Africa local market", "rank": 0}
    if arrangement == "remote":
        if country == "US":
            return {"label": "Remote priority 1 · United States", "rank": 1}
        if country == "GB":
            return {"label": "Remote priority 2 · United Kingdom", "rank": 2}
        if country in EUROPE_COUNTRY_CODES or "europe" in location:
            return {"label": "Remote priority 3 · Europe", "rank": 3}
        return {"label": "Remote priority 4 · Other international", "rank": 4}
    if arrangement in {"onsite", "hybrid"}:
        return {"label": "International on-site / hybrid", "rank": 5}
    return {"label": "Geographic priority unknown", "rank": 6}


def match_job_to_candidate(profile: dict[str, Any], job: dict[str, Any]) -> dict[str, Any]:
    """Calculate a transparent 0–100 evidence-fit score and separate eligibility."""
    if not isinstance(profile, dict) or not isinstance(job, dict):
        raise TypeError("profile and job must be objects")

    candidate_skills = {
        _normalise_skill(item.get("name"))
        for item in profile.get("skills", [])
        if isinstance(item, dict) and _normalise_skill(item.get("name"))
    }
    required = _strings(job.get("required_skills"))
    preferred = _strings(job.get("preferred_skills"))
    if not required and not preferred:
        # Accept the canonical job_skills representation, but never treat
        # arbitrary description mentions as confirmed requirements.
        for item in job.get("job_skills", []) if isinstance(job.get("job_skills"), list) else []:
            if not isinstance(item, dict):
                continue
            kind = item.get("requirement_type")
            if kind == "required":
                required.extend(_strings([item]))
            elif kind == "preferred":
                preferred.extend(_strings([item]))

    required_norm = {_normalise_skill(item) for item in required} - {""}
    preferred_norm = {_normalise_skill(item) for item in preferred} - {""}
    required_norm -= preferred_norm
    matched_required = sorted(required_norm & candidate_skills)
    missing_required = sorted(required_norm - candidate_skills)
    matched_preferred = sorted(preferred_norm & candidate_skills)
    missing_preferred = sorted(preferred_norm - candidate_skills)

    category_values = set()
    for assignment in job.get("category_assignments", []) if isinstance(job.get("category_assignments"), list) else []:
        if isinstance(assignment, dict) and isinstance(assignment.get("category"), str):
            category_values.add(assignment["category"])
    target_categories = {
        item.get("category") for item in profile.get("career_targets", [])
        if isinstance(item, dict) and isinstance(item.get("category"), str)
    }
    category_available = bool(category_values and target_categories)
    category_fit = bool(category_values & target_categories) if category_available else None

    level = infer_experience_level(job)
    preferred_levels = {
        item.casefold() for item in profile.get("preferences", {}).get("experience_levels", [])
        if isinstance(item, str)
    }
    level_available = level != "unspecified" and bool(preferred_levels)
    level_fit = level in preferred_levels if level_available else None

    components = []
    if required_norm or preferred_norm:
        if required_norm and preferred_norm:
            skill_score = (
                0.8 * (len(matched_required) / len(required_norm))
                + 0.2 * (len(matched_preferred) / len(preferred_norm))
            )
        elif required_norm:
            skill_score = len(matched_required) / len(required_norm)
        else:
            skill_score = len(matched_preferred) / len(preferred_norm)
        components.append(("skills", skill_score, 0.60))
    if category_available:
        components.append(("category", 1.0 if category_fit else 0.0, 0.25))
    if level_available:
        components.append(("experience_level", 1.0 if level_fit else 0.0, 0.15))

    weight_total = sum(weight for _, _, weight in components)
    score = round(100 * sum(value * weight for _, value, weight in components) / weight_total, 1) if weight_total else None

    return {
        "method": "deterministic_evidence_match",
        "method_version": METHOD_VERSION,
        "score": score,
        "score_meaning": "Evidence-fit score, not a probability of being hired.",
        "components": {
            name: round(value * 100, 1) for name, value, _ in components
        },
        "matched_required_skills": matched_required,
        "missing_required_skills": missing_required,
        "matched_preferred_skills": matched_preferred,
        "missing_preferred_skills": missing_preferred,
        "category_fit": category_fit,
        "matched_categories": sorted(category_values & target_categories),
        "experience_level": level,
        "experience_level_fit": level_fit,
        "eligibility": assess_eligibility(profile, job),
        "market_priority": market_priority(job),
        "limitations": [
            "Candidate skills are taken only from the supplied profile.",
            "Missing vacancy skill data is not inferred from description text.",
            "Eligibility is separate from skills fit and may remain unknown.",
        ],
    }
