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
| Jooble | Free REST API key, country-specific | Country-focused search; supports South African market queries and provides original listing links | Requires registration and a country-specific key. Current Jooble documentation lists 100 requests per day per country key, resetting at midnight UTC. The runner uses up to five pages per daily run by default. Reuse/display terms still require confirmation. Live API access is not yet verified. | **First South African integration candidate, pending key and terms check** |
| We Work Remotely | Public RSS feeds | Remote jobs across multiple categories; feed items link to source listings | Its RSS page invites feed use with attribution, but its broader terms restrict using WWR data to build a job-search service and state that product/API use is limited. Whether the RSS permission covers this project is not clear. Obtain written clarification before ingesting, storing or displaying listings. | **Do not enable; written permission/clarification required** |
| Remotive | Public API and RSS | Curated remote roles, searchable/filterable API | API listings are delayed by 24 hours. Must credit and link to Remotive. Terms restrict submitting its listings to third-party job indexes; defer until our display/indexing approach is confirmed to comply. | **Defer pending terms review** |
| Jobicy | Public REST API; no key required for standard feed | Remote jobs; structured job data and cursor pagination | Its fair-use policy raises a material restriction for competing job aggregators. Do not publish or enable its listings until written permission or a documented terms review confirms the intended use is allowed. | **Development-only prototype; not approved for public production** |
| USAJOBS | API credentials requested through developer portal | Public US government vacancies | Requires API access request and compliance with USAJOBS terms; government vacancies are only one segment of the market. | **Optional US-specific source** |

## Initial implementation decision

Start with **Jooble for South African discovery**, once a free country-specific key is obtained and its reuse/display terms are confirmed. The adapter is implemented but has only been tested with mocked responses; live API access is not yet verified. Current published free quota is 100 requests/day per country key, so the default five-page cap conserves quota.

Jobicy must remain disabled for public aggregation until its fair-use restriction is resolved in writing or through a documented terms review. We Work Remotely must remain disabled until written clarification confirms that its public RSS permission covers this job-discovery product. The RSS page's attribution invitation does not by itself resolve the broader job-search-service restriction.

Keeping source adapters separate means a failure or terms change at one provider will not stop other sources from syncing. These sources do not provide complete coverage of every South African, US, UK or European vacancy, so coverage limitations must be visible.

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
- We Work Remotely API terms and guidelines: https://weworkremotely.com/api-terms-and-guidelines
- Remotive API and terms: https://remotive.com/remote-jobs/api
- Jooble REST API documentation: https://help.jooble.org/en/support/solutions/articles/60001448238
- USAJOBS developer portal: https://developer.usajobs.gov/apirequest/index

## Review note

Provider terms, availability, rate limits and free access can change. Re-check the official documentation before production deployment and whenever a source changes its API or feed behaviour.
