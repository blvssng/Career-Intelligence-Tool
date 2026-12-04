# Job Source Strategy — Phase 2.1

## Purpose

Select reliable, low-cost and permitted sources for the Career Intelligence vacancy-ingestion pipeline. The initial implementation must work without paid subscriptions or API credits.

## Geographic and remote-priority rules

For remote vacancies, apply this ranking preference:

1. United States
2. United Kingdom
3. Europe
4. All other countries worldwide

This is a ranking preference, **not an exclusion rule**. Vacancies from every other country remain eligible for collection and discovery.

Store the employer's stated work-location eligibility separately from the employer's headquarters. A vacancy described as remote must not automatically be assumed to accept applicants from South Africa or worldwide.

Recommended normalised work-arrangement values:

- `remote_global`: explicitly open worldwide or to applicants in any country.
- `remote_country_restricted`: remote, but limited to one or more named countries.
- `remote_region_restricted`: remote, but limited to a named region (for example, US-only or Europe-only).
- `hybrid`: requires some on-site attendance.
- `onsite`: primarily workplace-based.
- `unknown`: source does not provide enough evidence.

Where the source does not clearly state eligibility, retain `unknown`; do not infer global eligibility from the word "remote".

## Initial source evaluation

| Source | Access model | Coverage and useful fields | Conditions / limitations | Decision |
|---|---|---|---|---|
| Jobicy | Public REST API; no key required for standard feed | Remote jobs; supports location, industry/category and keyword filters; structured job data and cursor pagination | Credit Jobicy and link to its listing. Public feed covers recent postings; direct original ATS application URLs require optional paid access. Respect fair-use rate limits and cache responses. | **First integration candidate** |
| We Work Remotely | Public RSS feeds | Remote jobs across multiple categories; feed items link to source listings | Attribute and link back to We Work Remotely. Feed categories may not map neatly to the four Career Intelligence categories, so our classifier must do the mapping. | **Second integration candidate** |
| Remotive | Public API and RSS | Curated remote roles, searchable/filterable API | API listings are delayed by 24 hours. Must credit and link to Remotive. Terms restrict submitting its listings to third-party job indexes; defer until our display/indexing approach is confirmed to comply. | **Defer pending terms review** |
| Jooble | Free REST API key, country-specific | Country-focused job search; response includes title, location, snippet, salary, source, link, company and update time | Current documentation describes 100 requests/day per key, with separate keys for country domains. Requires registration; check reuse/display terms before integration. | **Later candidate for country coverage** |
| USAJOBS | API credentials requested through developer portal | Public US government vacancies | Requires API access request and compliance with USAJOBS terms; government vacancies are only one segment of the market. | **Optional US-specific source** |

## Initial implementation decision

Start with **Jobicy**, then add **We Work Remotely** after the first adapter and tests are working.

Why this order:

1. Jobicy provides structured JSON without requiring a key or payment for the public feed.
2. Its API is designed for job-discovery products and allows storage and processing subject to attribution and fair-use conditions.
3. We Work Remotely provides a simple public RSS feed that can be integrated using Python's standard XML tooling or a small RSS dependency.
4. Keeping source adapters separate means a failure or terms change at one provider will not stop other sources from syncing.

These first integrations are remote-job sources, not a complete feed of every South African, US, UK or European vacancy. We will add country-specific sources as their access conditions are verified.

## Ingestion and data-handling requirements

Every source adapter should:

- Record source name, source job ID (when provided), original listing URL and retrieval timestamp.
- Preserve the original source location text and any explicit remote eligibility text.
- Capture publication/update dates when provided, without inventing missing dates.
- Normalise title, company, description, employment type, salary and location into canonical fields.
- Keep raw source payloads for troubleshooting where permitted.
- Deduplicate using source ID first, then a cautious cross-source fingerprint (normalised company, title, location and source URL).
- Preserve attribution and send users to the original vacancy page to apply.
- Respect documented rate limits, cache data and handle HTTP errors/retries.
- Mark a listing closed only when reliable source evidence supports that status; absence from a short feed alone is not enough unless the provider documents the feed as a complete active snapshot.
- Record source sync status and last successful sync time.

## What we will not do

- No paid API, paid scraper, paid proxy or paid AI service in the initial build.
- No CAPTCHA bypass, login-wall bypass or scraping that conflicts with source terms.
- No copying listings without attribution or removing the original application link.
- No assumption that a remote role is open to South African applicants unless eligibility evidence supports it.

## Official source documentation

- Jobicy API and fair-use terms: https://jobicy.com/jobs-rss-feed
- We Work Remotely RSS feed and attribution guidance: https://weworkremotely.com/remote-job-rss-feed
- Remotive API and terms: https://remotive.com/remote-jobs/api
- Jooble REST API documentation: https://help.jooble.org/en/support/solutions/articles/60001448238
- USAJOBS developer portal: https://developer.usajobs.gov/apirequest/index

## Review note

Provider terms, availability, rate limits and free access can change. Re-check the official documentation before production deployment and whenever a source changes its API or feed behaviour.
