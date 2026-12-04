# Phase 2.2 — First live source connector

## Implemented: Jobicy public remote-jobs API

The first connector is `ingestion/jobicy.py`. It uses Python's standard library, so it adds no third-party package and needs no API key for the public feed.

Run locally:

```bash
python -m ingestion.jobicy
```

Optional environment settings:

- `JOBICY_PAGE_SIZE`: 1–100 (default 100)
- `JOBICY_MAX_PAGES`: number of cursor pages to request (default 1)

The script prints JSON to standard output. It does not yet write to PostgreSQL; database persistence is a later milestone after the source record shape and validation are established.

## Important source coverage limitation

Jobicy is a **remote-only** source. It can contribute remote vacancies whose eligibility includes South Africa or worldwide, but it cannot provide comprehensive South African on-site and hybrid vacancies. The adapter preserves the provider's `jobGeo` eligibility text and never assumes that an unspecified remote role is globally eligible.

For South African local vacancies, the next connector candidates are:

- **Jooble South Africa:** free API access is documented as 100 requests per day per country key; a separate country-specific key is required. This needs a user-created key stored as a secret, never committed to GitHub. Review the provider's data reuse/display conditions before public display.
- **South African Government / DPSA vacancy circulars:** official weekly public-service vacancy information, but published as circulars and departmental pages rather than a general structured job API. This is a supplementary source and may need careful PDF/HTML extraction.
- **Department of Employment and Labour vacancies:** an official vacancy listing page, useful as a government source but not a broad private-sector vacancy feed.

These sources do not replace commercial job boards or provide complete coverage. The project must state source coverage honestly.

## Verification

Tests for mapping, global-versus-restricted remote eligibility, missing required fields, cursor pagination and duplicate source IDs are in `tests/test_jobicy_ingestion.py`.

Run:

```bash
python -m unittest discover -s tests -v
```

## Official documentation checked

- Jobicy API: https://jobicy.com/jobs-rss-feed
- Jobicy API implementation and examples: https://github.com/Jobicy/remote-jobs-api
- Jooble REST API documentation: https://help.jooble.org/en/support/solutions/articles/60001448238
- South African Government public-service vacancy circular: https://www.gov.za/about-government/government-jobs
- Department of Employment and Labour vacancies: https://www.labour.gov.za/Vacancies/Pages/Vacancies-List.aspx
