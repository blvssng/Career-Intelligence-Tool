"""Conservative experience-level inference for vacancy records."""
from __future__ import annotations
import re
from typing import Any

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


def infer_experience_level(job: dict[str, Any]) -> str:
    """Use explicit canonical evidence first; preserve ambiguous text as unknown."""
    if not isinstance(job, dict):
        return "unspecified"
    explicit = job.get("experience_level")
    if isinstance(explicit, str):
        token = LEVEL_ALIASES.get(explicit.casefold().strip(), explicit.casefold().strip())
        if token in LEVELS:
            return token
    text = " ".join(str(job.get(key) or "") for key in ("title", "description")).casefold()
    found = set()
    for phrase, level in LEVEL_ALIASES.items():
        if re.search(r"(?<![a-z])" + re.escape(phrase) + r"(?![a-z])", text):
            found.add(level)
    return next(iter(found)) if len(found) == 1 else "unspecified"
