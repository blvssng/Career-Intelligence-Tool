"""Read-only dashboard queries for persisted vacancy and source data."""
from __future__ import annotations
from typing import Any

class DashboardDataError(RuntimeError):
    """Raised when dashboard data cannot be read safely."""

def _fetch_dicts(cursor) -> list[dict[str, Any]]:
    rows = cursor.fetchall()
    if not rows:
        return []
    if isinstance(rows[0], dict):
        return rows
    columns = [item[0] for item in cursor.description]
    return [dict(zip(columns, row)) for row in rows]

def fetch_jobs(connection, *, search="", category="", experience_level="",
               work_arrangement="", remote_scope="", country_code="", limit=300):
    """Fetch active jobs with source, category and explicit skill evidence."""
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
        raise ValueError("limit must be between 1 and 1000")
    clauses = ["j.is_active = TRUE"]
    params = []
    if search.strip():
        clauses.append("(j.canonical_title ILIKE %s OR COALESCE(c.name, '') ILIKE %s OR COALESCE(j.description, '') ILIKE %s)")
        term = f"%{search.strip()}%"
        params.extend([term, term, term])
    if category:
        clauses.append("""EXISTS (SELECT 1 FROM job_category_assignments ca
            JOIN job_categories cat ON cat.id=ca.category_id
            WHERE ca.job_id=j.id AND cat.code=%s AND ca.review_status <> 'rejected')""")
        params.append(category)
    if experience_level:
        clauses.append("j.experience_level = %s")
        params.append(experience_level)
    if work_arrangement:
        clauses.append("j.work_arrangement = %s")
        params.append(work_arrangement)
    if remote_scope:
        clauses.append("j.remote_scope = %s")
        params.append(remote_scope)
    if country_code:
        if not isinstance(country_code, str) or len(country_code.strip()) != 2 or not country_code.strip().isalpha():
            raise ValueError("country_code must be a two-letter country code")
        clauses.append("j.country_code = %s")
        params.append(country_code.strip().upper())
    sql = f"""
        SELECT j.id::text AS id, j.canonical_title AS title,
            COALESCE(c.name, 'Company not specified') AS company,
            j.description, j.location_text, j.country_code, j.work_arrangement,
            j.remote_scope, j.eligible_country_codes, j.relocation_required,
            j.work_authorisation_notes, j.employment_type, j.experience_level,
            j.canonical_url AS source_url, j.posted_at::text AS posted_at,
            j.expires_at::text AS expires_at,
            COALESCE((SELECT jsonb_agg(DISTINCT jsonb_build_object(
                'category', cat.code, 'confidence', ca.confidence,
                'review_status', ca.review_status))
                FROM job_category_assignments ca
                JOIN job_categories cat ON cat.id=ca.category_id
                WHERE ca.job_id=j.id AND ca.review_status <> 'rejected'), '[]'::jsonb) AS category_assignments,
            COALESCE((SELECT jsonb_agg(DISTINCT jsonb_build_object(
                'name', sk.name, 'requirement_type', js.requirement_type))
                FROM job_skills js JOIN skills sk ON sk.id=js.skill_id
                WHERE js.job_id=j.id AND js.requirement_type IN ('required','preferred')), '[]'::jsonb) AS job_skills,
            COALESCE((SELECT jsonb_agg(DISTINCT jsonb_build_object(
                'name', src.name, 'url', COALESCE(jsr.source_url, r.source_url)))
                FROM job_source_records jsr
                JOIN raw_job_records r ON r.id=jsr.raw_record_id
                JOIN job_sources src ON src.id=r.source_id
                WHERE jsr.job_id=j.id), '[]'::jsonb) AS sources
        FROM jobs j LEFT JOIN companies c ON c.id=j.company_id
        WHERE {' AND '.join(clauses)}
        ORDER BY j.posted_at DESC NULLS LAST, j.first_seen_at DESC
        LIMIT %s
    """
    params.append(limit)
    cursor = connection.cursor()
    try:
        cursor.execute(sql, tuple(params))
        return _fetch_dicts(cursor)
    except Exception as exc:
        raise DashboardDataError(f"Could not load vacancies: {exc}") from exc
    finally:
        cursor.close()

def fetch_source_health(connection):
    cursor = connection.cursor()
    try:
        cursor.execute("""SELECT name, is_active,
            last_checked_at::text AS last_checked_at,
            last_successful_sync_at::text AS last_successful_sync_at, last_error
            FROM job_sources ORDER BY name""")
        return _fetch_dicts(cursor)
    except Exception as exc:
        raise DashboardDataError(f"Could not load source health: {exc}") from exc
    finally:
        cursor.close()

def fetch_dashboard_metrics(connection):
    cursor = connection.cursor()
    try:
        cursor.execute("""SELECT
            COUNT(*) FILTER (WHERE is_active) AS active_jobs,
            COUNT(*) FILTER (WHERE is_active AND country_code='ZA') AS south_africa_jobs,
            COUNT(*) FILTER (WHERE is_active AND posted_at >= now() - interval '7 days') AS posted_last_7_days
            FROM jobs""")
        row = cursor.fetchone()
        if isinstance(row, dict):
            return {key: int(row.get(key) or 0) for key in ("active_jobs", "south_africa_jobs", "posted_last_7_days")}
        return dict(zip(("active_jobs", "south_africa_jobs", "posted_last_7_days"),
                        (int(value or 0) for value in row)))
    except Exception as exc:
        raise DashboardDataError(f"Could not load dashboard metrics: {exc}") from exc
    finally:
        cursor.close()

def fetch_market_insights(connection):
    """Return aggregate market signals without exposing candidate information."""
    queries = {
        "categories": """
            SELECT cat.code AS label, COUNT(DISTINCT ca.job_id) AS vacancies
            FROM job_category_assignments ca
            JOIN job_categories cat ON cat.id=ca.category_id
            JOIN jobs j ON j.id=ca.job_id AND j.is_active=TRUE
            WHERE ca.review_status <> 'rejected'
            GROUP BY cat.code ORDER BY vacancies DESC, label
        """,
        "countries": """
            SELECT COALESCE(country_code, 'Unknown') AS label, COUNT(*) AS vacancies
            FROM jobs WHERE is_active=TRUE
            GROUP BY country_code ORDER BY vacancies DESC, label LIMIT 15
        """,
        "experience": """
            SELECT COALESCE(experience_level, 'unspecified') AS label, COUNT(*) AS vacancies
            FROM jobs WHERE is_active=TRUE
            GROUP BY experience_level ORDER BY vacancies DESC, label
        """,
        "skills": """
            SELECT sk.name AS label, COUNT(DISTINCT js.job_id) AS vacancies
            FROM job_skills js JOIN skills sk ON sk.id=js.skill_id
            JOIN jobs j ON j.id=js.job_id AND j.is_active=TRUE
            WHERE js.requirement_type IN ('required','preferred')
            GROUP BY sk.name ORDER BY vacancies DESC, label LIMIT 20
        """,
        "weekly_postings": """
            SELECT to_char(date_trunc('week', posted_at), 'YYYY-MM-DD') AS label,
                COUNT(*) AS vacancies
            FROM jobs WHERE is_active=TRUE AND posted_at IS NOT NULL
            GROUP BY date_trunc('week', posted_at)
            ORDER BY date_trunc('week', posted_at) DESC LIMIT 12
        """,
    }
    cursor = connection.cursor()
    try:
        result = {}
        for key, sql in queries.items():
            cursor.execute(sql)
            result[key] = _fetch_dicts(cursor)
        result["weekly_postings"].reverse()
        return result
    except Exception as exc:
        raise DashboardDataError(f"Could not load market insights: {exc}") from exc
    finally:
        cursor.close()
