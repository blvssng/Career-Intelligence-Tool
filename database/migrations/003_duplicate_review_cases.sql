-- Durable human-review queue for cross-source fingerprint matches.
-- Safe to apply once; the unique fingerprint makes pipeline upserts idempotent.
CREATE TABLE IF NOT EXISTS job_duplicate_review_cases (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 content_fingerprint TEXT NOT NULL UNIQUE,
 reason TEXT NOT NULL,
 matched_job_ids UUID[] NOT NULL,
 matched_sources JSONB NOT NULL DEFAULT '[]'::jsonb,
 status TEXT NOT NULL DEFAULT 'open'
   CHECK (status IN ('open','in_review','resolved','dismissed')),
 resolution_notes TEXT,
 first_seen_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 last_seen_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 resolved_at TIMESTAMPTZ,
 CHECK (cardinality(matched_job_ids) >= 2)
);
CREATE INDEX IF NOT EXISTS idx_job_duplicate_review_cases_status
 ON job_duplicate_review_cases(status, last_seen_at DESC);
