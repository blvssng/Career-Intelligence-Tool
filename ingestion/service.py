"""Application service joining pure job processing to PostgreSQL persistence."""
from __future__ import annotations

from typing import Any, Iterable

from ingestion.database import persist_processed_batch
from ingestion.pipeline import process_job_records


def ingest_records(connection, records: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """Validate/classify a source batch, then persist its accepted records."""
    processed = process_job_records(records)
    persisted = persist_processed_batch(connection, processed)
    return {
        "processing": processed["summary"],
        "persistence": persisted,
        "rejected_records": processed["rejected"],
        "source_duplicates": processed["source_duplicates"],
        "cross_source_review": processed["cross_source_review"],
    }
