"""Deterministic, explainable baseline classifier for data-career vacancies.

This is an intentionally small first version. It uses curated phrase signals,
supports multiple category labels, and returns evidence for every assignment.
It is not a trained or calibrated machine-learning model.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, Mapping

CATEGORY_SIGNALS: dict[str, dict[str, tuple[str, ...]]] = {
    "analytics": {
        "responsibilities": (
            "analyse datasets", "analyze datasets", "exploratory data analysis",
            "investigate trends", "business insights", "data quality analysis",
            "ad hoc analysis", "analyse business performance", "analyze business performance",
            "interpret data", "statistical analysis",
        ),
        "skills": (
            "data visualisation", "data visualization", "data cleaning",
            "descriptive statistics", "excel", "power query",
            "pandas", "reporting automation",
        ),
        "titles": (
            "data analyst", "reporting analyst", "analytics analyst",
            "data quality analyst", "operations data analyst",
        ),
    },
    "engineering": {
        "responsibilities": (
            "build data pipelines", "maintain data pipelines", "data ingestion",
            "etl", "elt", "data transformation", "data warehouse",
            "data lake", "workflow orchestration", "stream processing",
            "batch processing", "data infrastructure",
        ),
        "skills": (
            "apache airflow", "prefect", "dagster", "dbt", "apache spark",
            "apache kafka", "databricks", "snowflake", "data modelling",
            "data modeling", "pipeline orchestration",
        ),
        "titles": (
            "data engineer", "analytics engineer", "etl developer",
            "data pipeline engineer", "big data engineer",
        ),
    },
    "science": {
        "responsibilities": (
            "machine learning models", "predictive modelling",
            "predictive modeling", "statistical modelling",
            "statistical modeling", "design experiments",
            "hypothesis testing", "model evaluation", "forecasting models",
            "feature engineering", "causal inference",
        ),
        "skills": (
            "scikit-learn", "tensorflow", "pytorch", "xgboost",
            "statistical inference", "experimental design",
            "deep learning", "natural language processing",
        ),
        "titles": (
            "data scientist", "applied scientist", "machine learning analyst",
            "ml analyst", "predictive analytics analyst", "statistical analyst",
        ),
    },
    "bi": {
        "responsibilities": (
            "business intelligence", "develop dashboards", "dashboard development",
            "key performance indicators", "kpi reporting", "executive reporting",
            "management reporting", "semantic model", "business performance reporting",
        ),
        "skills": (
            "power bi", "tableau", "looker", "dax", "power bi service",
            "dimensional modelling", "dimensional modeling",
            "business intelligence tools",
        ),
        "titles": (
            "bi analyst", "bi developer", "business intelligence analyst",
            "business intelligence developer", "insights analyst",
            "decision support analyst",
        ),
    },
}

VALID_CATEGORIES = frozenset(CATEGORY_SIGNALS)
ASSIGN_THRESHOLD = 0.70
REVIEW_THRESHOLD = 0.45


@dataclass(frozen=True)
class CategoryResult:
    category: str
    score: float
    status: str
    evidence: Mapping[str, tuple[str, ...]]


def _normalise(value: str) -> str:
    value = value.lower()
    value = re.sub(r"[^a-z0-9+#.]+", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def _is_negated_context(text: str, start: int, end: int) -> bool:
    """Ignore a phrase when nearby wording clearly negates the signal."""
    before = text[max(0, start - 80):start]
    after = text[end:end + 40]

    negated_before = (
        r"\bnot\s+(?:(?:currently|directly|primarily)\s+)?"
        r"(?:responsible for|building|build|maintain|maintaining|develop|developing|"
        r"using|working with|required to use|involved in|performing|conducting|"
        r"experienced in|proficient in)\s*$"
    )
    absent_before = r"\b(?:no|without)\s+(?:prior\s+)?(?:\w+\s+){0,3}$"
    negated_after = r"^\s+(?:(?:is|are|was|were)\s+)?(?:not\s+)?(?:required|needed|necessary|used)\b"

    return bool(
        re.search(negated_before, before)
        or re.search(absent_before, before)
        or re.search(negated_after, after)
    )


def _find_matches(text: str, phrases: Iterable[str]) -> tuple[str, ...]:
    normalised = _normalise(text)
    matches = []
    for phrase in phrases:
        candidate = _normalise(phrase)
        if not candidate:
            continue
        pattern = re.compile(
            r"(?<![a-z0-9])" + re.escape(candidate) + r"(?![a-z0-9])"
        )
        if any(
            not _is_negated_context(normalised, match.start(), match.end())
            for match in pattern.finditer(normalised)
        ):
            matches.append(phrase)
    return tuple(matches)


def classify_job(
    title: str,
    description: str,
    required_skills: Iterable[str] = (),
) -> list[CategoryResult]:
    """Return category results at or above the review threshold.

    Responsibilities are matched only against the description, explicit
    required skills only against required_skills, and role signals only
    against the title. Scores are independent decision scores, not
    probabilities. Negated phrase mentions are excluded where recognised.
    """
    skills_text = " ".join(required_skills)
    results: list[CategoryResult] = []

    for category, signals in CATEGORY_SIGNALS.items():
        evidence = {
            "responsibilities": _find_matches(description, signals["responsibilities"]),
            "skills": _find_matches(skills_text, signals["skills"]),
            "titles": _find_matches(title, signals["titles"]),
        }
        responsibility_score = min(len(evidence["responsibilities"]) / 2, 1.0)
        skill_score = min(len(evidence["skills"]) / 2, 1.0)
        title_score = min(len(evidence["titles"]), 1.0)
        score = round(
            0.50 * responsibility_score
            + 0.30 * skill_score
            + 0.20 * title_score,
            4,
        )

        if score >= ASSIGN_THRESHOLD:
            status = "assigned"
        elif score >= REVIEW_THRESHOLD:
            status = "needs_review"
        else:
            continue

        results.append(CategoryResult(category, score, status, evidence))

    return sorted(results, key=lambda result: (-result.score, result.category))
