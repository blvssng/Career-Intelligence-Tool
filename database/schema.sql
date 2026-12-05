-- Career Intelligence: initial PostgreSQL schema
-- Canonical vacancies are separate from source records to support cross-source deduplication.
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE companies (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 name TEXT NOT NULL,
 normalized_name TEXT NOT NULL UNIQUE,
 website_url TEXT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE job_sources (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 name TEXT NOT NULL UNIQUE,
 source_type TEXT NOT NULL CHECK (source_type IN ('api','rss','feed','permitted_public_page','manual','sample')),
 base_url TEXT,
 terms_url TEXT,
 is_active BOOLEAN NOT NULL DEFAULT TRUE,
 last_checked_at TIMESTAMPTZ,
 last_successful_sync_at TIMESTAMPTZ,
 last_error TEXT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE raw_job_records (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 source_id UUID NOT NULL REFERENCES job_sources(id),
 external_id TEXT,
 source_url TEXT,
 retrieved_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 payload JSONB NOT NULL,
 processing_status TEXT NOT NULL DEFAULT 'pending'
   CHECK (processing_status IN ('pending','processed','rejected','error','duplicate')),
 processing_error TEXT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 UNIQUE (source_id, external_id)
);

CREATE TABLE jobs (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 company_id UUID REFERENCES companies(id),
 canonical_title TEXT NOT NULL,
 normalized_title TEXT NOT NULL,
 description TEXT NOT NULL,
 location_text TEXT,
 city TEXT,
 region TEXT,
 country_code CHAR(2),
 work_arrangement TEXT CHECK (work_arrangement IN ('onsite','hybrid','remote','unspecified')),
 remote_scope TEXT CHECK (remote_scope IN ('worldwide','country','region','listed_countries','unspecified')) DEFAULT 'unspecified',
 eligible_country_codes TEXT[] NOT NULL DEFAULT '{}',
 relocation_required BOOLEAN,
 work_authorisation_notes TEXT,
 employment_type TEXT CHECK (employment_type IN ('permanent','contract','temporary','internship','graduate','part_time','freelance','unspecified')) DEFAULT 'unspecified',
 experience_level TEXT CHECK (experience_level IN ('graduate','internship','entry','junior','associate','intermediate','senior','lead','principal','manager','unspecified')) DEFAULT 'unspecified',
 experience_min_years NUMERIC(4,1),
 experience_max_years NUMERIC(4,1),
 salary_min NUMERIC(14,2),
 salary_max NUMERIC(14,2),
 salary_currency CHAR(3),
 posted_at TIMESTAMPTZ,
 expires_at TIMESTAMPTZ,
 first_seen_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 last_seen_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 is_active BOOLEAN NOT NULL DEFAULT TRUE,
 canonical_url TEXT,
 content_fingerprint TEXT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 CHECK (experience_min_years IS NULL OR experience_min_years >= 0),
 CHECK (experience_max_years IS NULL OR experience_max_years >= 0),
 CHECK (experience_min_years IS NULL OR experience_max_years IS NULL OR experience_max_years >= experience_min_years),
 CHECK (salary_min IS NULL OR salary_min >= 0),
 CHECK (salary_max IS NULL OR salary_max >= 0),
 CHECK (salary_min IS NULL OR salary_max IS NULL OR salary_max >= salary_min)
);
-- Fingerprints are review hints, not unique identities. Do not auto-merge cross-source matches.
CREATE INDEX idx_jobs_fingerprint ON jobs(content_fingerprint) WHERE content_fingerprint IS NOT NULL;
CREATE INDEX idx_jobs_country_posted ON jobs(country_code, posted_at DESC);
CREATE INDEX idx_jobs_experience ON jobs(experience_level);
CREATE INDEX idx_jobs_active_posted ON jobs(is_active, posted_at DESC);

CREATE TABLE job_source_records (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
 raw_record_id UUID NOT NULL UNIQUE REFERENCES raw_job_records(id) ON DELETE CASCADE,
 source_external_id TEXT,
 source_url TEXT,
 is_primary_source BOOLEAN NOT NULL DEFAULT FALSE,
 linked_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_job_source_records_job ON job_source_records(job_id);

CREATE TABLE job_categories (
 id SMALLSERIAL PRIMARY KEY,
 code TEXT NOT NULL UNIQUE CHECK (code IN ('analytics','engineering','science','bi')),
 name TEXT NOT NULL UNIQUE,
 description TEXT NOT NULL
);
INSERT INTO job_categories (code,name,description) VALUES
 ('analytics','Data Analytics','Analysis, reporting, data quality and insight.'),
 ('engineering','Data Engineering','Data ingestion, transformation, orchestration and pipelines.'),
 ('science','Data Science','Statistics, experimentation, predictive modelling and machine learning.'),
 ('bi','Business Intelligence','Business reporting, KPIs, BI platforms and semantic models.')
ON CONFLICT (code) DO NOTHING;

CREATE TABLE job_category_assignments (
 job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
 category_id SMALLINT NOT NULL REFERENCES job_categories(id),
 confidence NUMERIC(5,4) NOT NULL CHECK (confidence BETWEEN 0 AND 1),
 evidence JSONB NOT NULL DEFAULT '[]'::jsonb,
 classifier_name TEXT NOT NULL,
 classifier_version TEXT NOT NULL,
 review_status TEXT NOT NULL DEFAULT 'unreviewed'
   CHECK (review_status IN ('unreviewed','accepted','rejected','needs_review')),
 classified_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 PRIMARY KEY (job_id, category_id, classifier_version)
);

CREATE TABLE skills (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 name TEXT NOT NULL UNIQUE,
 normalized_name TEXT NOT NULL UNIQUE,
 skill_type TEXT NOT NULL DEFAULT 'technical'
   CHECK (skill_type IN ('technical','business','methodology','platform','other'))
);
CREATE TABLE job_skills (
 job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
 skill_id UUID NOT NULL REFERENCES skills(id),
 requirement_type TEXT NOT NULL DEFAULT 'unspecified'
   CHECK (requirement_type IN ('required','preferred','mentioned','unspecified')),
 evidence TEXT,
 extraction_method TEXT NOT NULL,
 extraction_version TEXT NOT NULL,
 PRIMARY KEY (job_id, skill_id, requirement_type, extraction_version)
);

CREATE TABLE candidate_profiles (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 display_name TEXT,
 headline TEXT,
 summary TEXT,
 years_experience NUMERIC(4,1) CHECK (years_experience IS NULL OR years_experience >= 0),
 qualifications JSONB NOT NULL DEFAULT '[]'::jsonb,
 experience_history JSONB NOT NULL DEFAULT '[]'::jsonb,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE candidate_preferences (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 candidate_id UUID NOT NULL UNIQUE REFERENCES candidate_profiles(id) ON DELETE CASCADE,
 preferred_category_codes TEXT[] NOT NULL DEFAULT ARRAY['analytics','engineering','science','bi'],
 preferred_experience_levels TEXT[] NOT NULL DEFAULT ARRAY['graduate','internship','entry','junior','associate','intermediate','senior','lead','principal','manager'],
 preferred_country_codes TEXT[] NOT NULL DEFAULT ARRAY['ZA'],
 include_international BOOLEAN NOT NULL DEFAULT TRUE,
 preferred_work_arrangements TEXT[] NOT NULL DEFAULT ARRAY['remote','hybrid','onsite'],
 preferred_employment_types TEXT[] NOT NULL DEFAULT ARRAY['permanent','contract','internship','graduate','part_time'],
 remote_worldwide_only BOOLEAN NOT NULL DEFAULT FALSE,
 updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 CHECK (preferred_category_codes <@ ARRAY['analytics','engineering','science','bi']::TEXT[])
);
CREATE TABLE candidate_skills (
 candidate_id UUID NOT NULL REFERENCES candidate_profiles(id) ON DELETE CASCADE,
 skill_id UUID NOT NULL REFERENCES skills(id),
 proficiency TEXT CHECK (proficiency IN ('beginner','intermediate','advanced','expert','unspecified')),
 years_used NUMERIC(4,1) CHECK (years_used IS NULL OR years_used >= 0),
 evidence TEXT,
 PRIMARY KEY (candidate_id, skill_id)
);

CREATE TABLE match_results (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 candidate_id UUID NOT NULL REFERENCES candidate_profiles(id) ON DELETE CASCADE,
 job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
 match_score NUMERIC(5,2) NOT NULL CHECK (match_score BETWEEN 0 AND 100),
 matching_method TEXT NOT NULL,
 method_version TEXT NOT NULL,
 explanation JSONB NOT NULL DEFAULT '{}'::jsonb,
 eligibility_status TEXT NOT NULL DEFAULT 'unknown'
   CHECK (eligibility_status IN ('eligible','possibly_eligible','ineligible','unknown')),
 calculated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 UNIQUE (candidate_id, job_id, method_version)
);
CREATE INDEX idx_match_results_candidate_score ON match_results(candidate_id, match_score DESC);

CREATE TABLE applications (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 candidate_id UUID NOT NULL REFERENCES candidate_profiles(id) ON DELETE CASCADE,
 job_id UUID NOT NULL REFERENCES jobs(id),
 status TEXT NOT NULL DEFAULT 'saved'
   CHECK (status IN ('saved','preparing','applied','assessment','interview','offer','rejected','withdrawn','archived')),
 applied_at TIMESTAMPTZ,
 next_action_at TIMESTAMPTZ,
 notes TEXT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 UNIQUE (candidate_id, job_id)
);

CREATE TABLE pipeline_runs (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 source_id UUID REFERENCES job_sources(id),
 pipeline_name TEXT NOT NULL,
 status TEXT NOT NULL CHECK (status IN ('running','succeeded','partial','failed')),
 started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 finished_at TIMESTAMPTZ,
 records_fetched INTEGER NOT NULL DEFAULT 0,
 records_accepted INTEGER NOT NULL DEFAULT 0,
 records_rejected INTEGER NOT NULL DEFAULT 0,
 duplicates_found INTEGER NOT NULL DEFAULT 0,
 error_summary TEXT,
 metrics JSONB NOT NULL DEFAULT '{}'::jsonb
);


-- Cross-source fingerprint matches are retained as durable human-review cases.
-- A fingerprint is a review hint, never a unique job identity or auto-merge key.
CREATE TABLE job_duplicate_review_cases (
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
CREATE INDEX idx_job_duplicate_review_cases_status
 ON job_duplicate_review_cases(status, last_seen_at DESC);
