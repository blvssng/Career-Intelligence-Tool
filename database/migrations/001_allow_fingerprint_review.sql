-- Fingerprints are similarity hints, not globally unique job identities.
-- Preserve cross-source matches separately until a human confirms a merge.
DROP INDEX IF EXISTS uq_jobs_fingerprint;
CREATE INDEX IF NOT EXISTS idx_jobs_fingerprint
    ON jobs(content_fingerprint)
    WHERE content_fingerprint IS NOT NULL;
