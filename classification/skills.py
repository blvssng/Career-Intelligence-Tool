"""Conservative deterministic extraction of structured job-skill evidence.

Description mentions default to 'mentioned'. They become required/preferred
only when nearby wording explicitly signals that requirement.
"""
from __future__ import annotations
import re
from typing import Any

EXTRACTION_VERSION = "1.0"
SKILL_CATALOG = {
    "python": "Python", "sql": "SQL", "excel": "Excel", "microsoft excel": "Excel",
    "power bi": "Power BI", "tableau": "Tableau", "looker": "Looker", "qlik": "Qlik",
    "pandas": "Pandas", "numpy": "NumPy", "spark": "Apache Spark", "apache spark": "Apache Spark",
    "hadoop": "Hadoop", "dbt": "dbt", "airflow": "Apache Airflow", "apache airflow": "Apache Airflow",
    "snowflake": "Snowflake", "databricks": "Databricks", "aws": "AWS",
    "amazon web services": "AWS", "azure": "Microsoft Azure", "microsoft azure": "Microsoft Azure",
    "gcp": "Google Cloud", "google cloud": "Google Cloud", "bigquery": "BigQuery",
    "redshift": "Amazon Redshift", "postgresql": "PostgreSQL", "postgres": "PostgreSQL",
    "mysql": "MySQL", "sql server": "Microsoft SQL Server", "microsoft sql server": "Microsoft SQL Server",
    "git": "Git", "docker": "Docker", "kubernetes": "Kubernetes",
    "tensorflow": "TensorFlow", "pytorch": "PyTorch", "scikit-learn": "scikit-learn",
    "machine learning": "Machine Learning", "deep learning": "Deep Learning",
    "statistics": "Statistics", "statistical analysis": "Statistical Analysis",
    "sas": "SAS", "spss": "SPSS", "etl": "ETL", "elt": "ELT",
    "data modelling": "Data Modelling", "data modeling": "Data Modeling",
    "data visualisation": "Data Visualisation", "data visualization": "Data Visualization",
    "business intelligence": "Business Intelligence", "dax": "DAX",
    "power query": "Power Query", "sharepoint": "SharePoint",
}
_REQUIRED = re.compile(r"\b(required|must[- ]have|essential|minimum requirements?|you will need|strong (?:knowledge|proficiency|experience)|proficient in|requirements? include|experience with|experience in)\b", re.I)
_PREFERRED = re.compile(r"\b(preferred|nice to have|desirable|bonus|advantageous|ideally|would be a plus)\b", re.I)
_NOT_REQUIRED = re.compile(r"\\b(not required|not essential|not mandatory|optional)\\b", re.I)


def _normalised(value: str) -> str:
    return re.sub(r"[^a-z0-9+#]+", " ", value.casefold()).strip()


def _skill_pattern(alias: str) -> re.Pattern:
    escaped = re.escape(alias).replace(r"\ ", r"\s+")
    return re.compile(r"(?<![a-z0-9])" + escaped + r"(?![a-z0-9])", re.I)


_PATTERNS = [(alias, canonical, _skill_pattern(alias))
             for alias, canonical in sorted(SKILL_CATALOG.items(), key=lambda item: -len(item[0]))]


def _requirement_type(evidence: str, skill_start: int, skill_end: int) -> str:
    signals = []
    for pattern, kind in ((_REQUIRED, "required"), (_PREFERRED, "preferred")):
        for marker in pattern.finditer(evidence):
            distance = max(skill_start - marker.end(), marker.start() - skill_end, 0)
            signals.append((distance, kind))
    if not signals:
        return "mentioned"
    nearest = min(distance for distance, _ in signals)
    negative_distances = []
    for marker in _NOT_REQUIRED.finditer(evidence):
        negative_distances.append(max(skill_start - marker.end(), marker.start() - skill_end, 0))
    if negative_distances and min(negative_distances) <= nearest:
        return "mentioned"
    nearest_kinds = {kind for distance, kind in signals if distance == nearest}
    return nearest_kinds.pop() if len(nearest_kinds) == 1 else "mentioned"


def _items(values: Any) -> list[str]:
    if not isinstance(values, (list, tuple, set)):
        return []
    result = []
    for item in values:
        value = item.get("name") if isinstance(item, dict) else item
        if isinstance(value, str) and value.strip():
            result.append(value.strip())
    return result


def extract_job_skills(
    description: str,
    *,
    structured_required: Any = None,
    structured_preferred: Any = None,
) -> list[dict[str, str]]:
    """Extract known skill names and conservative requirement evidence."""
    if not isinstance(description, str):
        description = ""
    found: dict[str, dict[str, str]] = {}

    def add(name: str, kind: str, evidence: str):
        key = _normalised(name)
        if not key:
            return
        priority = {"mentioned": 0, "preferred": 1, "required": 2}
        existing = found.get(key)
        if existing is None or priority[kind] > priority[existing["requirement_type"]]:
            found[key] = {
                "name": name, "normalized_name": key,
                "requirement_type": kind, "evidence": evidence[:300],
                "extraction_method": "deterministic_skill_dictionary",
                "extraction_version": EXTRACTION_VERSION,
            }

    for name in _items(structured_required):
        add(name, "required", "Explicit structured source field: required")
    for name in _items(structured_preferred):
        add(name, "preferred", "Explicit structured source field: preferred")

    for segment in re.split(r"(?<=[.!?;])\s+|[\n\r]+", description):
        excerpt = segment.strip()
        if not excerpt:
            continue
        matched_spans = []
        for alias, canonical, pattern in _PATTERNS:
            for match in pattern.finditer(excerpt):
                if any(start <= match.start() and end >= match.end()
                       and prior_canonical != canonical
                       for start, end, prior_canonical in matched_spans):
                    continue
                add(canonical, _requirement_type(excerpt, match.start(), match.end()), excerpt)
                matched_spans.append((match.start(), match.end(), canonical))

    return sorted(found.values(), key=lambda item: (item["name"].casefold(), item["requirement_type"]))
