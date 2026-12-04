# Career Intelligence — Product Requirements

## Product vision
A specialised job discovery, matching and market-intelligence platform for data careers. It is not a general job board: vacancies must materially involve analytics, data engineering, data science or BI.

## Confirmed scope
- **Categories:** Data Analytics, Data Engineering, Data Science, Business Intelligence (BI).
- **Experience:** graduate, internship, entry-level, junior, associate, intermediate, senior, lead, principal and manager.
- **Geography:** South Africa and international markets.
- **Work arrangements:** on-site, hybrid, remote and unspecified.
- **Eligibility:** distinguish worldwide remote from country- or region-restricted remote, relocation requirements and work authorisation.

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
4. **Validation:** validate required fields and normalise titles, companies, locations, dates and employment types. Log invalid records and reasons.
5. **Deduplication:** detect source-level and cross-source duplicates using external IDs, canonical URLs and normalised content fingerprints. Review uncertain matches.
6. **Classification:** assign one or more categories using responsibilities, skills, role purpose and title evidence. Store confidence, evidence and classifier version.
7. **Experience classification:** infer seniority from explicit labels, years required and responsibility scope. Preserve unknown or conflicting evidence.
8. **Eligibility:** store physical location, work arrangement, remote scope, eligible countries, relocation and work-authorisation notes separately.
9. **Skill extraction:** normalise skills and distinguish required, preferred and merely mentioned skills where possible.
10. **Matching:** rank vacancies using explainable skill, experience, category and location fit. Evaluate hard eligibility separately. Scores are not hiring probabilities.
11. **Application assistance:** draft CV and cover-letter suggestions using candidate-provided facts only. Require human review; never invent credentials.
12. **Application tracking:** support saved, preparing, applied, assessment, interview, offer, rejected, withdrawn and archived.
13. **Market intelligence:** report demand by category, skill, experience, geography, work arrangement, employer and source.
14. **Pipeline monitoring:** record run status, fetched/accepted/rejected records, duplicates and errors.
15. **Privacy and security:** keep secrets in environment variables or a cloud secret manager. Never commit private CVs or personal application data.

## Non-functional requirements
- Modular components for ingestion, processing, classification, matching, persistence and interface.
- Repeatable pipelines, deterministic baseline rules, clear errors and automated tests.
- Provenance, validation, deduplication and explicit unknown values.
- Explainable recommendations and classification decisions.
- Source adapters and canonical models to support new sources.
- Local development and containerised cloud deployment.
- Respect source terms, rate limits and access restrictions; never bypass CAPTCHAs or access controls.

## MVP acceptance criteria
1. Load documented sample data and at least one permitted live source.
2. Validate, normalise and preserve source records.
3. Detect exact duplicates and flag likely cross-source duplicates.
4. Classify all four categories, including multi-label roles and confidence/evidence.
5. Identify experience levels and represent uncertainty.
6. Distinguish South African, international, remote and location-restricted vacancies.
7. Persist canonical jobs and skills in PostgreSQL.
8. Produce explainable candidate-job rankings.
9. Track applications and show basic market analytics.
10. Run tests from a clean clone and deploy a cloud-hosted interface.

## Out of scope for MVP
- Automatic application submission without user approval.
- Circumventing job-board restrictions or anti-bot controls.
- General non-data job discovery.
- Treating match scores as hiring probabilities.
- Advanced agent workflows before the core pipeline is reliable.

## Success measures
Track ingestion success, validation failure, duplicate rate, category coverage, low-confidence review rate, skill extraction coverage, recommendation relevance (Precision@5 and NDCG@10 using user feedback), and application-tracking usage. Report denominators and evaluation periods.
