# Phase 2.2 — Ingestion connector status

## South Africa is included

South Africa is a dedicated collection market. The first country-specific search will use Jooble's South African API key and location query, for example `South Africa` and later selected cities such as Johannesburg, Cape Town, Durban and Pretoria. We will collect local on-site, hybrid and remote vacancies where the source provides them.

This is separate from international remote eligibility. A remote vacancy from another country is not considered open to a South African applicant unless the source explicitly indicates that eligibility.

## Jooble adapter

`ingestion/jooble.py` is a country-specific REST API adapter. It accepts a Jooble API key through the `JOOBLE_API_KEY` environment variable and defaults to the South African API base URL. It supports a configurable API URL so country-specific keys can be used for other Jooble domains.

Jooble's published documentation states that each country domain requires its own API key and the free plan allows 100 requests per day per country key. The quota resets at midnight UTC. The adapter must remain within this limit.

Run after obtaining a South African key:

```bash
export JOOBLE_API_KEY="your-key"
export JOOBLE_API_BASE_URL="https://za.jooble.org/api/"
python -m ingestion.jooble
```

Never commit the key. Use a local `.env` file (already ignored by Git) or GitHub Actions/Streamlit secrets for deployment.

## Jobicy status — permission review required

A Jobicy connector prototype exists in `ingestion/jobicy.py`, but it is **not approved for public production use yet**. Jobicy's published fair-use policy restricts redistribution to competing job aggregation platforms. Since Career Intelligence is intended to aggregate and rank vacancies, obtain written permission or confirm that the intended use is permitted before enabling Jobicy in the public product. Until then, treat it as a development-only adapter and do not publish its listings.

## South African public-sector sources

The South African Government's Government Jobs page directs jobseekers to national/provincial department vacancy pages and the Public Service Vacancy Circular. The Department of Employment and Labour also maintains a vacancies page. These are useful official sources, but they are not a single general-purpose structured job API. Evaluate them as a separate public-sector ingestion adapter, starting with links and metadata and only extracting documents where permitted.

Official references:
- Jooble REST API: https://help.jooble.org/en/support/solutions/articles/60001448238
- Jooble API key setup: https://help.jooble.org/en/support/solutions/articles/60000922689
- South African Government jobs: https://www.gov.za/about-government/government-jobs
- Department of Employment and Labour vacancies: https://www.labour.gov.za/Vacancies/Pages/Vacancies-List.aspx
- Jobicy fair-use policy: https://github.com/Jobicy/remote-jobs-api#fair-use-and-restrictions

## Coverage limitations

Jooble's free allowance and country-specific keys may constrain broad multi-country polling. Begin with South Africa first. Add US, UK and selected European Jooble keys only if free access and terms remain suitable. Continue to retain global remote roles from sources whose terms allow aggregation.

## Verification

Unit tests in `tests/test_jooble_ingestion.py` mock HTTP responses and test key handling, request structure and canonical field mapping. They do not verify live API access; a real API smoke test requires a user-created key.
