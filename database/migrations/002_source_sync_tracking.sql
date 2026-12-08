ALTER TABLE job_sources
    ADD COLUMN IF NOT EXISTS last_checked_at TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS last_successful_sync_at TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS last_error TEXT;
