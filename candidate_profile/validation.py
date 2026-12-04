"""Validate the public Career Intelligence candidate-profile format.

This module checks structure and evidence references only. It does not verify
whether a candidate's claims are true and must not be used as a substitute
for candidate review.
"""
from __future__ import annotations

from datetime import date
from typing import Any

PROFILE_VERSION = "1.0"
CATEGORIES = {"analytics", "engineering", "science", "bi"}
EVIDENCE_TYPES = {"resume", "portfolio", "candidate_confirmation"}
PROFICIENCY_LEVELS = {"beginner", "intermediate", "advanced", "expert"}
WORK_ARRANGEMENTS = {"remote", "hybrid", "onsite"}


class ProfileValidationError(ValueError):
    """Raised when a candidate profile is structurally invalid."""


def _require_text(value: Any, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ProfileValidationError(f"{field} must be a non-empty string")


def _require_list(value: Any, field: str) -> None:
    if not isinstance(value, list):
        raise ProfileValidationError(f"{field} must be a list")


def _check_date(value: Any, field: str, *, optional: bool = True) -> None:
    if value is None and optional:
        return
    _require_text(value, field)
    try:
        date.fromisoformat(value + "-01" if len(value) == 7 else value)
    except ValueError as exc:
        raise ProfileValidationError(f"{field} must be YYYY-MM or YYYY-MM-DD") from exc
    if len(value) not in (7, 10):
        raise ProfileValidationError(f"{field} must be YYYY-MM or YYYY-MM-DD")


def validate_profile(profile: dict[str, Any]) -> None:
    """Raise ProfileValidationError unless profile structure is consistent."""
    if not isinstance(profile, dict):
        raise ProfileValidationError("profile must be an object")
    if profile.get("profile_version") != PROFILE_VERSION:
        raise ProfileValidationError(f"profile_version must be {PROFILE_VERSION}")

    identity = profile.get("identity")
    if not isinstance(identity, dict):
        raise ProfileValidationError("identity must be an object")
    _require_text(identity.get("display_name"), "identity.display_name")
    _require_text(identity.get("country_code"), "identity.country_code")

    evidence = profile.get("evidence")
    _require_list(evidence, "evidence")
    evidence_ids: set[str] = set()
    for index, item in enumerate(evidence):
        field = f"evidence[{index}]"
        if not isinstance(item, dict):
            raise ProfileValidationError(f"{field} must be an object")
        _require_text(item.get("id"), f"{field}.id")
        _require_text(item.get("source_label"), f"{field}.source_label")
        if item.get("source_type") not in EVIDENCE_TYPES:
            raise ProfileValidationError(f"{field}.source_type is not supported")
        if item["id"] in evidence_ids:
            raise ProfileValidationError(f"duplicate evidence id: {item['id']}")
        evidence_ids.add(item["id"])

    def check_refs(refs: Any, field: str) -> None:
        _require_list(refs, field)
        unknown = set(refs) - evidence_ids
        if unknown:
            raise ProfileValidationError(
                f"{field} references unknown evidence ids: {', '.join(sorted(unknown))}"
            )

    _require_list(profile.get("career_targets"), "career_targets")
    for index, target in enumerate(profile["career_targets"]):
        field = f"career_targets[{index}]"
        if target.get("category") not in CATEGORIES:
            raise ProfileValidationError(f"{field}.category is not supported")
        _require_text(target.get("role_title"), f"{field}.role_title")

    for section in ("education", "experience", "projects", "skills", "certifications"):
        _require_list(profile.get(section), section)

    for index, item in enumerate(profile["education"]):
        field = f"education[{index}]"
        _require_text(item.get("qualification"), f"{field}.qualification")
        _require_text(item.get("institution"), f"{field}.institution")
        _check_date(item.get("start_date"), f"{field}.start_date")
        _check_date(item.get("end_date"), f"{field}.end_date")

    for index, item in enumerate(profile["experience"]):
        field = f"experience[{index}]"
        for key in ("id", "employer", "role_title"):
            _require_text(item.get(key), f"{field}.{key}")
        _check_date(item.get("start_date"), f"{field}.start_date")
        _check_date(item.get("end_date"), f"{field}.end_date")
        _require_list(item.get("responsibilities"), f"{field}.responsibilities")
        _require_list(item.get("achievements"), f"{field}.achievements")
        for a_index, achievement in enumerate(item["achievements"]):
            _require_text(achievement.get("description"), f"{field}.achievements[{a_index}].description")
            check_refs(achievement.get("evidence_refs"), f"{field}.achievements[{a_index}].evidence_refs")

    for index, item in enumerate(profile["projects"]):
        field = f"projects[{index}]"
        for key in ("id", "name", "summary"):
            _require_text(item.get(key), f"{field}.{key}")
        check_refs(item.get("evidence_refs"), f"{field}.evidence_refs")

    for index, item in enumerate(profile["skills"]):
        field = f"skills[{index}]"
        _require_text(item.get("name"), f"{field}.name")
        if item.get("category") not in CATEGORIES:
            raise ProfileValidationError(f"{field}.category is not supported")
        proficiency = item.get("proficiency")
        if proficiency is not None and proficiency not in PROFICIENCY_LEVELS:
            raise ProfileValidationError(f"{field}.proficiency is not supported")
        check_refs(item.get("evidence_refs"), f"{field}.evidence_refs")

    for index, item in enumerate(profile["certifications"]):
        field = f"certifications[{index}]"
        _require_text(item.get("name"), f"{field}.name")
        _require_text(item.get("issuer"), f"{field}.issuer")

    preferences = profile.get("preferences", {})
    if not isinstance(preferences, dict):
        raise ProfileValidationError("preferences must be an object")
    arrangements = preferences.get("work_arrangements", [])
    _require_list(arrangements, "preferences.work_arrangements")
    if not set(arrangements).issubset(WORK_ARRANGEMENTS):
        raise ProfileValidationError("preferences.work_arrangements contains an unsupported value")
