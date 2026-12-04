# Career Intelligence

A specialised job discovery, matching and market-intelligence platform for data careers.

## Career focus
- Data Analytics
- Data Engineering
- Data Science
- Business Intelligence (BI)

Supports graduate through experienced roles across South Africa and international markets. Jobs are classified using responsibilities and skills, not titles alone, and may belong to multiple categories.

## Current project stage
**Foundation implemented:** formal requirements, initial PostgreSQL schema, classification policy, deterministic multi-label classifier baseline and unit tests. Job ingestion, database integration, matching, dashboard and cloud deployment remain planned work.

## Documentation
- [Product requirements](docs/requirements.md)
- [PostgreSQL schema](database/schema.sql)
- [Job classification rules](docs/classification-rules.md)

## Code structure
- `classification/rules.py` — explainable baseline job classifier.
- `tests/test_classification.py` — classification unit tests.
- `database/schema.sql` — initial relational schema.

## Planned architecture
Permitted job sources → raw records → validation and normalisation → canonical PostgreSQL data → classification and matching → candidate dashboard, application tracking and market analytics.

## Technology direction
Python, PostgreSQL, SQLAlchemy, Pandas, Pydantic, pytest, Streamlit and Docker. NLP/ML components will be introduced after a reliable baseline pipeline is in place.

## Principles
- Preserve source provenance and separate raw records from canonical jobs.
- Explain classification and recommendation decisions.
- Treat match scores as ranking aids, not hiring probabilities.
- Never assume every remote role is worldwide.
- Require human review before application content is submitted.
- Never commit API keys, private CVs or personal application records.
- Respect source terms, rate limits and access controls.
