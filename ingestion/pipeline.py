"""Pure ingestion processing stage: validate, classify and flag duplicates.

No network or database writes happen here. Source adapters supply raw mapped
records; this module returns accepted records, rejected records and review
queues so persistence can be added independently.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Any, Iterable

from classification.rules import classify_job
from classification.experience import infer_experience_level
from classification.skills import extract_job_skills
from ingestion.canonical import JobRecordError, normalise_job_record


def process_job_records(records: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """Process a batch without silently merging uncertain cross-source jobs.

    Exact source duplicates are identified by (source_name, external_id).
    Cross-source fingerprint matches are retained and sent for review; they
    are never automatically collapsed into one canonical job.
    """
    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, str]] = []
    source_duplicates: list[dict[str, str]] = []
    seen_source_keys: set[tuple[str, str]] = set()
    records_received = 0

    for index, raw in enumerate(records):
        records_received += 1
        try:
            job = normalise_job_record(raw)
        except (JobRecordError, TypeError, ValueError) as exc:
            rejected.append({"record_index": str(index), "reason": str(exc)})
            continue

        source_key = (job["source_name"].casefold(), job["source_external_id"])
        if source_key in seen_source_keys:
            source_duplicates.append({
                "source_name": job["source_name"],
                "source_external_id": job["source_external_id"],
            })
            continue
        seen_source_keys.add(source_key)

        categories = classify_job(job["title"], job["description"])
        job["category_assignments"] = [
            {
                "category": item.category,
                "confidence": item.score,
                "review_status": "needs_review" if item.status == "needs_review" else "unreviewed",
                "evidence": {key: list(value) for key, value in item.evidence.items()},
                "classifier_name": "deterministic_phrase_rules",
                "classifier_version": "1.0",
            }
            for item in categories
        ]
        if job.get("experience_level") == "unspecified":
            job["experience_level"] = infer_experience_level(job)
        job["job_skills"] = extract_job_skills(job.get("description") or "")
        accepted.append(job)

    by_fingerprint: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for job in accepted:
        fingerprint = job.get("content_fingerprint")
        if fingerprint:
            by_fingerprint[fingerprint].append(job)

    cross_source_review = []
    for fingerprint, matches in by_fingerprint.items():
        source_names = {item["source_name"].casefold() for item in matches}
        if len(source_names) > 1:
            cross_source_review.append({
                "content_fingerprint": fingerprint,
                "records": [
                    {
                        "source_name": item["source_name"],
                        "source_external_id": item["source_external_id"],
                        "source_url": item["source_url"],
                    }
                    for item in matches
                ],
                "reason": "Matching company, title and location across sources; manual review required.",
            })

    return {
        "accepted": accepted,
        "rejected": rejected,
        "source_duplicates": source_duplicates,
        "cross_source_review": cross_source_review,
        "summary": {
            "records_received": records_received,
            "records_accepted": len(accepted),
            "records_rejected": len(rejected),
            "source_duplicates": len(source_duplicates),
            "cross_source_review_groups": len(cross_source_review),
        },
    }
