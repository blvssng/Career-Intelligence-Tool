# Job Classification Rules

## Output
Classify each vacancy into zero, one or several categories:
- `analytics` — Data Analytics
- `engineering` — Data Engineering
- `science` — Data Science
- `bi` — Business Intelligence

Each assignment stores category, confidence (0–1), evidence, classifier name/version and review status. Until calibrated against labelled examples, confidence is a decision score, not a statistical probability. Evaluate categories independently; scores do not need to sum to 1.

## Evidence hierarchy
1. Day-to-day responsibilities and deliverables.
2. Explicit required skills, tools and methods.
3. Role purpose and team context.
4. Job title.

Title is an initial signal, not the final decision. A tool mention alone is insufficient. Python appearing once in a generic software developer description does not make it a data role.

## Data Analytics — analytics
Responsibilities: analyse datasets for business/operational questions; clean and interpret data; define metrics; investigate trends; perform ad hoc analysis and communicate insights.
Signals: SQL, Excel, Python/R for analysis, descriptive statistics, exploratory analysis, data cleaning, visualisation and reporting.
Do not classify solely because a role uses spreadsheets or produces routine reports without meaningful analysis.

## Data Engineering — engineering
Responsibilities: build and maintain ingestion/transformation pipelines; implement ETL/ELT; operate warehouses/lakes; orchestrate workflows; improve data reliability, quality and performance.
Signals: SQL, Python/Scala/Java for data systems, Airflow/Prefect/Dagster, Spark/Kafka, dbt, cloud data platforms, APIs and batch/stream processing.
Do not classify generic backend engineering as data engineering merely because it connects to a database.

## Data Science — science
Responsibilities: develop/evaluate statistical or machine-learning models; design experiments; perform hypothesis testing; build predictive/forecasting/optimisation models; explain model performance and limitations.
Signals: statistics, probability, experimental design, Python/R data-science libraries, machine learning, feature engineering, model evaluation, forecasting and causal inference.
Do not classify every analyst using Python as data science; require meaningful modelling, inference or experimentation.

## Business Intelligence — bi
Responsibilities: develop business-facing dashboards and KPI reporting; build BI models/semantic layers; translate stakeholder needs into metrics; automate recurring management reporting.
Signals: Power BI, Tableau, Looker, DAX, Power Query, semantic models, dimensional modelling, KPI design and dashboard development.
BI may also be analytics or engineering when responsibilities support those labels.

## Multi-label examples
| Evidence | Expected labels |
|---|---|
| SQL analysis, Excel, dashboards, business recommendations | analytics; possibly bi |
| Airflow pipelines, dbt transformations, warehouse modelling | engineering; possibly bi |
| Predictive models, experimentation, statistical evaluation | science |
| Power BI dashboards, DAX, KPI definitions, stakeholder reporting | bi; possibly analytics |
| Analytics Engineer owning dbt models and warehouse pipelines | engineering + bi; analytics only if analytical work is substantial |
| Data Scientist owning production feature pipelines | science + engineering when pipeline ownership is substantial |
| Generic Software Engineer mentioning Python and PostgreSQL | unclassified unless data-platform work is central |

## Initial scoring
For each category, use responsibilities evidence 0.50, required-skill evidence 0.30, role-purpose/title evidence 0.20.
- Score >= 0.70: assign category.
- 0.45–0.69: needs review.
- < 0.45: do not assign.

These are MVP starting thresholds, not validated performance claims. Tune against manually labelled examples. Avoid double-counting repeated mentions and account for negation/context.

## Experience classification
Normalised levels: graduate, internship, entry, junior, associate, intermediate, senior, lead, principal, manager, unspecified.
Use explicit wording first, years of experience second, and scope/ownership/mentoring/strategy as supporting evidence. Store minimum and maximum years separately. Preserve conflicts and unknowns rather than forcing a precise level.

## Geography and remote eligibility
Store physical location separately from arrangement and eligibility:
- Arrangement: onsite / hybrid / remote / unspecified.
- Remote scope: worldwide / country / region / listed countries / unspecified.
- Eligible country codes, if explicit.
- Relocation required: true / false / unknown.
- Work-authorisation notes.

Examples:
- “Remote, South Africa only” => remote + country scope + ZA eligibility.
- “Remote worldwide” => remote + worldwide scope.
- “Hybrid, London” => hybrid + GB location; not remote.
- “Remote in EMEA” => remote + region scope; do not assume every country is eligible.
- No remote wording => do not infer remote eligibility.

## Exclusions and review
Leave unclassified: generic software development without substantive data focus; IT support; general business roles without data responsibilities; incidental data/tool mentions; insufficient descriptions.
Send for review: conflicting category evidence, ambiguous seniority, unclear remote/work-authorisation rules, borderline scores and uncertain cross-source duplicates.

## Evaluation
Create a manually reviewed sample covering all categories, multi-label jobs, generic software roles and ambiguous descriptions. Measure per-category precision, recall and F1, plus multi-label micro/macro F1. Inspect false positives and false negatives. Version every classifier and evaluation dataset.
