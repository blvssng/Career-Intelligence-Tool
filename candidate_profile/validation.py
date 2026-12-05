"""Validate the public Career Intelligence candidate-profile format.

This module checks structure and evidence references only. It does not verify
whether a candidate's claims are true and must not be used as a substitute
for candidate review.
"""
from __future__ import annotations

import re
from datetime import date
from typing import Any

PROFILE_VERSION = "1.0"
CATEGORIES = {"analytics", "engineering", "science", "bi"}
EVIDENCE_TYPES = {"resume", "portfolio", "candidate_confirmation"}
PROFICIENCY_LEVELS = {"beginner", "intermediate", "advanced", "expert"}
WORK_ARRANGEMENTS = {"remote", "hybrid", "onsite"}


class ProfileValidationError(ValueError):
    """Raised when a candidate profile is structurally invalid."""


def _require_object(value: Any, field: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ProfileValidationError(f"{field} must be an object")
    return value


def _require_text(value: Any, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ProfileValidationError(f"{field} must be a non-empty string")


def _require_list(value: Any, field: str) -> None:
    if not isinstance(value, list):
        raise ProfileValidationError(f"{field} must be a list")


def _check_date(value: Any, field: str, *, optional: bool = True) -> date | None:
    if value is None and optional:
        return None
    _require_text(value, field)
    if len(value) not in (7, 10):
        raise ProfileValidationError(f"{field} must be YYYY-MM or YYYY-MM-DD")
    try:
        return date.fromisoformat(value + "-01" if len(value) == 7 else value)
    except ValueError as exc:
        raise ProfileValidationError(f"{field} must be YYYY-MM or YYYY-MM-DD") from exc


def _check_date_order(start: date | None, end: date | None, field: str) -> None:
    if start is not None and end is not None and end < start:
        raise ProfileValidationError(f"{field}.end_date must not be before start_date")


def validate_profile(profile: dict[str, Any]) -> None:
    """Raise ProfileValidationError unless profile structure is consistent."""
    if not isinstance(profile, dict):
        raise ProfileValidationError("profile must be an object")
    if profile.get("profile_version") != PROFILE_VERSION:
        raise ProfileValidationError(f"profile_version must be {PROFILE_VERSION}")

    identity = _require_object(profile.get("identity"), "identity")
    _require_text(identity.get("display_name"), "identity.display_name")
    country_code = identity.get("country_code")
    _require_text(country_code, "identity.country_code")
    if not re.fullmatch(r"[A-Z]{2}", country_code):
        raise ProfileValidationError("identity.country_code must be a two-letter uppercase ISO code")

    evidence = profile.get("evidence")
    _require_list(evidence, "evidence")
    evidence_ids: set[str] = set()
    for index, raw_item in enumerate(evidence):
        field = f"evidence[{index}]"
        item = _require_object(raw_item, field)
        _require_text(item.get("id"), f"{field}.id")
        _require_text(item.get("source_label"), f"{field}.source_label")
        if item.get("source_type") not in EVIDENCE_TYPES:
            raise ProfileValidationError(f"{field}.source_type is not supported")
        if item["id"] in evidence_ids:
            raise ProfileValidationError(f"duplicate evidence id: {item['id']}")
        evidence_ids.add(item["id"])

    def check_refs(refs: Any, field: str) -> None:
        _require_list(refs, field)
        for index, reference in enumerate(refs):
            _require_text(reference, f"{field}[{index}]")
        unknown = set(refs) - evidence_ids
        if unknown:
            raise ProfileValidationError(
                f"{field} references unknown evidence ids: {', '.join(sorted(unknown))}"
            )

    career_targets = profile.get("career_targets")
    _require_list(career_targets, "career_targets")
    priorities: set[int] = set()
    for index, raw_target in enumerate(career_targets):
        field = f"career_targets[{index}]"
        target = _require_object(raw_target, field)
        if target.get("category") not in CATEGORIES:
            raise ProfileValidationError(f"{field}.category is not supported")
        _require_text(target.get("role_title"), f"{field}.role_title")
        priority = target.get("priority")
        if priority is not None:
            if isinstance(priority, bool) or not isinstance(priority, int) or priority < 1:
                raise ProfileValidationError(f"{field}.priority must be a positive integer")
            if priority in priorities:
                raise ProfileValidationError(f"duplicate career target priority: {priority}")
            priorities.add(priority)

    for section in ("education", "experience", "projects", "skills", "certifications"):
        _require_list(profile.get(section), section)

    for index, raw_item in enumerate(profile["education"]):
        field = f"education[{index}]"
        item = _require_object(raw_item, field)
        _require_text(item.get("qualification"), f"{field}.qualification")
        _require_text(item.get("institution"), f"{field}.institution")
        start = _check_date(item.get("start_date"), f"{field}.start_date")
        end = _check_date(item.get("end_date"), f"{field}.end_date")
        _check_date_order(start, end, field)

    for index, raw_item in enumerate(profile["experience"]):
        field = f"experience[{index}]"
        item = _require_object(raw_item, field)
        for key in ("id", "employer", "role_title"):
            _require_text(item.get(key), f"{field}.{key}")
        start = _check_date(item.get("start_date"), f"{field}.start_date")
        end = _check_date(item.get("end_date"), f"{field}.end_date")
        _check_date_order(start, end, field)
        responsibilities = item.get("responsibilities")
        _require_list(responsibilities, f"{field}.responsibilities")
        for r_index, responsibility in enumerate(responsibilities):
            _require_text(responsibility, f"{field}.responsibilities[{r_index}]")
        achievements = item.get("achievements")
        _require_list(achievements, f"{field}.achievements")
        for a_index, raw_achievement in enumerate(achievements):
            achievement_field = f"{field}.achievements[{a_index}]"
            achievement = _require_object(raw_achievement, achievement_field)
            _require_text(achievement.get("description"), f"{achievement_field}.description")
            check_refs(achievement.get("evidence_refs"), f"{achievement_field}.evidence_refs")

    for index, raw_item in enumerate(profile["projects"]):
        field = f"projects[{index}]"
        item = _require_object(raw_item, field)
        for key in ("id", "name", "summary"):
            _require_text(item.get(key), f"{field}.{key}")
        check_refs(item.get("evidence_refs"), f"{field}.evidence_refs")

    for index, raw_item in enumerate(profile["skills"]):
        field = f"skills[{index}]"
        item = _require_object(raw_item, field)
        _require_text(item.get("name"), f"{field}.name")
        if item.get("category") not in CATEGORIES:
            raise ProfileValidationError(f"{field}.category is not supported")
        proficiency = item.get("proficiency")
        if proficiency is not None and proficiency not in PROFICIENCY_LEVELS:
            raise ProfileValidationError(f"{field}.proficiency is not supported")
        check_refs(item.get("evidence_refs"), f"{field}.evidence_refs")

    for index, raw_item in enumerate(profile["certifications"]):
        field = f"certifications[{index}]"
        item = _require_object(raw_item, field)
        _require_text(item.get("name"), f"{field}.name")
        _require_text(item.get("issuer"), f"{field}.issuer")
        if "date_awarded" in item:
            _check_date(item.get("date_awarded"), f"{field}.date_awarded")

    preferences = profile.get("preferences", {})
    preferences = _require_object(preferences, "preferences")
    arrangements = preferences.get("work_arrangements", [])
    _require_list(arrangements, "preferences.work_arrangements")
    for index, arrangement in enumerate(arrangements):
        _require_text(arrangement, f"preferences.work_arrangements[{index}]")
    if not set(arrangements).issubset(WORK_ARRANGEMENTS):
        raise ProfileValidationError("preferences.work_arrangements contains an unsupported value")
