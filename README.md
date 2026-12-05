# Career Intelligence
### A focused job discovery and career-market intelligence platform for data professionals

Career Intelligence is being built to help people find relevant opportunities in **Data Analytics, Data Engineering, Data Science and Business Intelligence (BI)**.

Instead of searching every kind of job, the platform focuses on roles where working with data is a meaningful part of the job. It will collect vacancies from permitted sources, organise and classify them, help candidates understand how well a role fits their skills, and show what the data-job market is asking for.

**Our goal:** make it easier to discover relevant data careers, understand the skills employers are seeking, and manage applications in one place.

---

## Who is it for?

- People starting their careers, including graduates, interns and entry-level applicants.
- Junior and intermediate professionals looking for their next opportunity.
- More experienced data professionals exploring senior, lead or specialist roles.

The platform will cover **South Africa and international opportunities**. It will distinguish roles based in a country from remote roles that are genuinely open to applicants worldwide. A job labelled “remote” will not automatically be treated as open to every country.

## Geographic and remote-job priorities

The platform covers South Africa and international opportunities. For **remote vacancies**, the initial recommendation priority is:

1. United States
2. United Kingdom
3. Europe
4. All other countries worldwide

This is a ranking preference, **not a country exclusion**. Opportunities from every other country remain eligible for collection and discovery.

We will distinguish genuinely global remote roles from country- or region-restricted remote roles. A vacancy labelled "remote" will not automatically be treated as open to applicants in South Africa or worldwide. The platform will retain the location eligibility stated by the source and mark it as unknown when the evidence is insufficient.

## Phase 2: Job source strategy

The initial South African source candidate is Jooble's country-specific API, subject to obtaining a free API key and confirming its reuse/display terms. A Jooble adapter exists, but live access has not been verified. Jobicy has a development-only prototype and must remain disabled for public aggregation until written permission or a clear terms review confirms the intended use is allowed. We Work Remotely publishes a public RSS feed with attribution guidance, but broader terms restrict use of its data in job-search services; keep it disabled until written clarification confirms this project is permitted. We will enable sources one at a time and preserve links to original vacancies.

See [Job Source Strategy](docs/source-strategy.md) for the source evaluation, access conditions, geographic rules and integration decisions. Provider terms and free-tier limits will be rechecked before deployment.

## Geographic coverage and remote priorities

South Africa is a **dedicated local market**, not an afterthought. We will collect South African on-site, hybrid and remote vacancies, including city-level opportunities where sources support them. Separately, we will collect international remote roles that explicitly accept applicants in South Africa.

For international remote recommendations, the location ranking is:
1. United States
2. United Kingdom
3. Europe
4. All other countries worldwide

This ranking is a preference, not an exclusion. All other countries remain searchable. We distinguish worldwide remote roles from country- or region-restricted roles; "remote" alone does not mean a role accepts applicants in South Africa.

## The four career areas

| Career area | Examples of roles | What we look for |
|---|---|---|
| **Data Analytics** | Data Analyst, Reporting Analyst, Data Quality Analyst | Analysing data, finding trends, answering business questions and communicating insights |
| **Data Engineering** | Data Engineer, Analytics Engineer, ETL Developer | Building data pipelines, integrating sources and maintaining data platforms |
| **Data Science** | Data Scientist, ML Analyst, Predictive Analytics Analyst | Statistics, experimentation, predictive models and machine learning |
| **Business Intelligence (BI)** | BI Analyst, BI Developer, Insights Analyst | Dashboards, KPIs, reporting systems and business intelligence tools |

A vacancy can fit more than one area. We classify jobs using their responsibilities and required skills—not just their job title. For example, an Analytics Engineer role may be classified as both Data Engineering and BI.

---

## How the platform will work

<pre>
Permitted job sources
        ↓
1. Collect vacancies
        ↓
2. Validate, clean and standardise data
        ↓
3. Detect duplicates and update existing vacancies
        ↓
4. Classify roles and extract skills
        ↓
5. Store structured vacancies in PostgreSQL
        ↓
6. Match jobs to candidate preferences and skills
        ↓
7. Present job discovery, application tools and market insights
</pre>

### Daily job updates

Job opportunities change constantly, so freshness is a core requirement—not an optional extra.

Once the ingestion service is implemented and deployed, it will:
- Run automatically at least once every day (target: around 06:00 South African time).
- Check connected sources for newly published and changed vacancies.
- Update existing records rather than repeatedly inserting the same job.
- Mark vacancies closed or expired when reliable source evidence is available.
- Record when each source was last checked and when it last synced successfully.
- Report failed sources and retry temporary errors.
- Allow an on-demand refresh where appropriate.

**Important project status:** daily updates are part of the agreed design, but they are not live yet. Source adapters, canonical validation, classification, duplicate-review logic and a PostgreSQL persistence layer are implemented and unit-tested. Live source polling, a configured PostgreSQL service and scheduled refreshes still need activation and verification. The first Streamlit dashboard is implemented and tested against PostgreSQL in CI, but still needs a configured database and hosting deployment. A scheduled run also cannot guarantee that every publisher exposes new vacancies every day.

---

## What we are building

| Component | Purpose | Planned technology |
|---|---|---|
| Job collection | Connect to permitted job APIs and feeds | Python, Requests and source-specific adapters |
| Data processing | Validate, clean, standardise and deduplicate vacancy records | Python, Pandas, Pydantic |
| Database | Store source records, jobs, skills, categories and applications | PostgreSQL |
| Job classification | Identify analytics, engineering, science and BI roles | Explainable Python rules, then evaluated NLP/ML |
| Job matching | Rank opportunities against candidate skills and preferences | Python; later hybrid rule-based and semantic matching |
| Daily automation | Run scheduled refreshes and record pipeline health | Cloud scheduler/workflow runner |
| User interface | Present vacancies, recommendations and insights | Streamlit |
| Testing and deployment | Verify reliability and host the application | pytest, GitHub Actions, Docker and cloud hosting |

---

## Project roadmap

We are developing the platform in stages so that each part can be tested before the next is added.

| Stage | What we will deliver | Status |
|---|---|---|
| **1. Product definition** | Define the audience, career categories, geographic coverage and requirements | <badge color="success">Completed</badge> |
| **2. Project foundation** | Set up GitHub structure, documentation and initial PostgreSQL schema | <badge color="success">Completed</badge> |
| **3. Classification foundation** | Build the first explainable multi-category classifier and unit tests | <badge color="success">Initial version committed</badge> |
| **4. Job ingestion** | Build source adapters, sync runner and source monitoring | <badge color="success">Jooble runner implemented; live API key pending</badge> |
| **5. Data engineering pipeline** | Validate, classify, detect duplicates and persist vacancies | <badge color="success">Implemented and tested against PostgreSQL 16 in CI</badge> |
| **6. Daily automation** | Schedule refreshes and monitor source health | <badge color="warning">Opt-in workflow prepared; secrets and source approval pending</badge> |
| **7. Candidate matching** | Compare vacancies with skills, experience and preferences | <badge color="success">Deterministic baseline implemented and tested</badge> |
| **8. Dashboard and insights** | Build job discovery, session-based saved jobs, CSV tracker export, source health and vacancy market insights | <badge color="success">Initial dashboard and core market insights implemented; broader analytics pending</badge> |
| **9. Cloud deployment** | Deploy the platform and verify scheduled operation | Planned |

---

## Current repository structure

```text
Career-Intelligence-Tool/
├── .github/workflows/       # Tests and opt-in daily ingestion
├── candidate_profile/       # Candidate profile validation
├── classification/          # Explainable category rules and skill extraction
├── database/schema.sql      # PostgreSQL schema
├── database/migrations/     # Versioned schema migrations
├── docs/                    # Product, source and technical documentation
├── examples/                # Fictional candidate profile
├── ingestion/               # Adapters, processing, persistence and sync runner
├── matching/                # Explainable candidate-to-vacancy matching
├── app.py                   # Streamlit job discovery dashboard
├── dashboard_data.py        # Parameterised PostgreSQL dashboard queries
├── scripts/                 # Deployment and smoke-test scripts
├── requirements.txt         # Streamlit Community Cloud dependency entrypoint
├── requirements-app.txt     # Optional dashboard dependencies
├── requirements-db.txt      # Optional PostgreSQL dependency
├── tests/                   # Unit and PostgreSQL integration tests
└── README.md
```

## Current implementation status

The repository currently includes:
- Defined product scope and functional requirements.
- Four data-career categories and multi-label classification rules.
- An initial relational database design for vacancies, sources, skills, candidates, preferences, matches and applications.
- A first deterministic classifier with unit tests.
- An initial candidate-profile structure validator, fictional sample profile and tests for evidence references, categories, dates and preferences.
- A GitHub Actions workflow configured to run the Python tests.
- A Streamlit dashboard for vacancy discovery, filters, candidate-profile upload, match explanations, source health, market insights and session-only saved-job tracking with CSV export. Install it with `pip install -r requirements-app.txt` and run `streamlit run app.py` after configuring PostgreSQL.
- A versioned skill-extraction baseline that distinguishes required, preferred and merely mentioned skills. Mentioned skills are not used as match requirements; see [skill extraction documentation](docs/skill-extraction.md).

The Jooble and development-only Jobicy adapters, canonical normalisation, batch classification, duplicate review, PostgreSQL persistence code and Jooble sync runner are implemented. A first deterministic candidate-matching engine now compares explicit candidate skills, category targets and experience preferences with vacancy evidence, while assessing geographic eligibility separately; see [Phase 4 matching design](docs/phase-4-matching.md). The runner records successful, partial and failed syncs, and does not deactivate existing jobs when a source request fails. PostgreSQL persistence now has automated integration tests against a real PostgreSQL 16 service in GitHub Actions, in addition to DB-API unit tests. Jooble live access still requires a user-created API key and a final terms/reuse check. Jobicy remains disabled for public aggregation pending permission review. Daily live collection and hosted deployment are not yet active. The first dashboard is implemented but requires a configured database and hosting deployment. A $0 prototype deployment path using Streamlit Community Cloud and Neon Free is documented in [the deployment guide](docs/free-deployment.md), including US-hosting and candidate-data privacy caveats. Candidate matching has a deterministic baseline. The pipeline now extracts and persists structured skill evidence using conservative requirement wording; unknown terms are not invented. It also infers only unambiguous experience levels and preserves conflicts as unspecified.

## Project principles

1. **Relevant over broad:** focus on genuine data-related opportunities.
2. **Evidence-based classification:** use responsibilities and skills, not keyword matching alone.
3. **Freshness with transparency:** show when data was last updated and identify source failures.
4. **Explainable matching:** show why a role is recommended; never present a match score as a guarantee of employment.
5. **Responsible assistance:** never invent a candidate's skills or qualifications; keep the candidate in control of applications.
6. **Responsible data collection:** use permitted sources, follow their terms and rate limits, and protect personal information.

## Documentation

- [Formal product requirements](docs/requirements.md)
- [Database schema](database/schema.sql)
- [Database persistence setup](docs/database-persistence.md)
- [Daily ingestion automation](docs/daily-ingestion.md)
- [Job classification rules](docs/classification-rules.md)
- [Candidate profile and master CV design](docs/candidate-profile-and-master-cv.md)
- [Phase 4 matching design and limitations](docs/phase-4-matching.md)
- [Dashboard setup and privacy boundaries](docs/dashboard.md)
- [Conservative job-skill extraction](docs/skill-extraction.md)
- [Experience-level inference](docs/experience-classification.md)
- [Free deployment guide and privacy checklist](docs/free-deployment.md)
- [Fictional candidate profile example](examples/sample_candidate_profile.json)
- Candidate profile structure validator: `candidate_profile/validation.py`

## Follow the project

**Repository:** https://github.com/blvssng/Career-Intelligence-Tool

Career Intelligence is an evolving portfolio project demonstrating data engineering foundations, data quality, database design, explainable classification, automation and applied analytics. The roadmap and implementation status will be kept up to date as the project progresses.
