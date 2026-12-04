# Career Intelligence — Product Requirements

## Product vision
A specialised job discovery, matching and market-intelligence platform for data careers. It is not a general job board: vacancies must materially involve analytics, data engineering, data science or BI.

## Confirmed scope
- **Categories:** Data Analytics, Data Engineering, Data Science, Business Intelligence (BI).
- **Experience:** graduate, internship, entry-level, junior, associate, intermediate, senior, lead, principal and manager.
- **Geography:** South Africa and international markets.
- **Work arrangements:** on-site, hybrid, remote and unspecified.
- **Eligibility:** distinguish worldwide remote from country- or region-restricted remote, relocation requirements and work authorisation.
- **Freshness:** automatically refresh vacancy data every day, with a manual refresh option.

### Category examples
- **Analytics:** Data Analyst, Reporting Analyst, Data Quality Analyst, Operations Data Analyst.
- **Engineering:** Data Engineer, Analytics Engineer, ETL Developer, Data Pipeline Engineer, Big Data Engineer.
- **Science:** Data Scientist, Applied Data Scientist, ML Analyst, Predictive Analytics Analyst, Statistical Analyst.
- **BI:** BI Analyst, BI Developer, Insights Analyst, data-focused Business Analyst, Decision Support Analyst.

Categories are multi-label, not mutually exclusive.

## Functional requirements
1. **Candidate profile:** store skills, proficiency, experience, qualifications and optional CV text.
2. **Preferences:** store preferred categories, experience levels, countries, work arrangements, employment types and salary expectations.
3. **Ingestion:** import vacancies from permitted APIs, feeds and sources whose terms allow collection; preserve source URL, retrieval time and original payload.
4. **Scheduled refresh:** run the ingestion pipeline automatically at least once every 24 hours. The default target is a daily run around 06:00 South African time (04:00 UTC), configurable by deployment environment.
5. **Manual refresh:** provide an authorised manual trigger for an on-demand refresh, with protection against overlapping runs.
6. **Incremental updates:** fetch new and changed vacancies where supported; use idempotent upserts so repeated runs do not create duplicate jobs.
7. **Vacancy lifecycle:** detect removed, closed or expired roles where the source provides reliable evidence. Mark stale records inactive only under a documented source-specific policy; do not assume a missing result means a vacancy closed.
8. **Freshness visibility:** show each source's last attempted and last successful sync, run outcome, newest posting/retrieval time and any source that is delayed or failing.
9. **Resilience:** retry transient failures with bounded backoff, isolate source failures so one unavailable source does not stop all others, and log errors and run metrics.
10. **Validation:** validate required fields and normalise titles, companies, locations, dates and employment types. Log invalid records and reasons.
11. **Deduplication:** detect source-level and cross-source duplicates using external IDs, canonical URLs and normalised content fingerprints. Review uncertain matches.
12. **Classification:** assign one or more categories using responsibilities, skills, role purpose and title evidence. Store confidence, evidence and classifier version.
13. **Experience classification:** infer seniority from explicit labels, years required and responsibility scope. Preserve unknown or conflicting evidence.
14. **Eligibility:** store physical location, work arrangement, remote scope, eligible countries, relocation and work-authorisation notes separately.
15. **Skill extraction:** normalise skills and distinguish required, preferred and merely mentioned skills where possible.
16. **Matching:** rank vacancies using explainable skill, experience, category and location fit. Evaluate hard eligibility separately. Scores are not hiring probabilities.
17. **Application assistance:** draft CV and cover-letter suggestions using candidate-provided facts only. Require human review; never invent credentials.
18. **Application tracking:** support saved, preparing, applied, assessment, interview, offer, rejected, withdrawn and archived.
19. **Market intelligence:** report demand by category, skill, experience, geography, work arrangement, employer and source.
20. **Pipeline monitoring:** record run status, fetched/accepted/rejected records, duplicates, changes, inactive vacancies and errors.
21. **Privacy and security:** keep secrets in environment variables or a cloud secret manager. Never commit private CVs or personal application data.

## Non-functional requirements
- Modular components for ingestion, processing, classification, matching, persistence and interface.
- Repeatable, idempotent pipelines, deterministic baseline rules, clear errors and automated tests.
- Provenance, validation, deduplication and explicit unknown values.
- Explainable recommendations and classification decisions.
- Source adapters and canonical models to support new sources.
- Daily scheduling must use a reliable cloud scheduler/workflow runner; it must not depend on a developer's laptop or an open browser session.
- Respect source terms, rate limits, API quotas and access restrictions; never bypass CAPTCHAs or access controls.
- Report actual source coverage and update times honestly. A daily pipeline run cannot guarantee every publisher has posted or exposed new vacancies that day.

## MVP acceptance criteria
1. Load documented sample data and at least one permitted live source.
2. Validate, normalise and preserve source records.
3. Detect exact duplicates and flag likely cross-source duplicates.
4. Classify all four categories, including multi-label roles and confidence/evidence.
5. Identify experience levels and represent uncertainty.
6. Distinguish South African, international, remote and location-restricted vacancies.
7. Persist canonical jobs and skills in PostgreSQL.
8. Run an automated daily refresh and support a manual refresh.
9. Demonstrate idempotency: repeating the same source payload does not create duplicate canonical jobs.
10. Show per-source last-successful-sync and pipeline status.
11. Handle a failed source without losing successful results from other sources.
12. Produce explainable candidate-job rankings, track applications and show basic market analytics.
13. Run tests from a clean clone and deploy a cloud-hosted interface.

## Out of scope for MVP
- Automatic application submission without user approval.
- Circumventing job-board restrictions or anti-bot controls.
- General non-data job discovery.
- Treating match scores as hiring probabilities.
- Advanced agent workflows before the core pipeline is reliable.

## Success measures
Track ingestion success, source freshness, scheduled-run completion rate, validation failure, duplicate rate, new/changed/closed vacancy counts, category coverage, low-confidence review rate, skill extraction coverage, recommendation relevance (Precision@5 and NDCG@10 using user feedback), and application-tracking usage. Report denominators and evaluation periods.
