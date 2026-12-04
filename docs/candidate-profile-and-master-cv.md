# Candidate Profile and Master CV Design

## Purpose

Career Intelligence uses one structured candidate profile as the source of truth for explainable job matching and application-document preparation. The master CV is the human-readable representation of that profile. Tailored CVs are controlled, vacancy-specific views of the same verified facts.

The candidate owns and reviews the facts stored in the profile and approves every tailored document before use.

## Evidence model

Every material profile claim should be traceable to one or more evidence records. The initial evidence types are:

- `resume`: information stated in a candidate-provided CV.
- `portfolio`: a project, demonstration or case study published by the candidate.
- `candidate_confirmation`: a fact the candidate has explicitly confirmed.

Evidence records identify the source and, where practical, a section or project. They do not imply independent third-party verification. A candidate-confirmed achievement is recorded as candidate-confirmed, not externally audited.

The profile distinguishes:

1. **Professional evidence:** employment, qualifications and workplace achievements.
2. **Project evidence:** work demonstrated in portfolio projects, including methods, tools, datasets and outcomes.
3. **Career direction:** target roles and developing capabilities. These are preferences, not claims of established professional experience.

Skills should link to evidence. Proficiency is optional and must not be inferred from a tool merely appearing in a project.

## Profile workflow

1. Import or enter candidate-confirmed facts.
2. Attach evidence references to experience, projects, achievements and skills.
3. Review uncertain or unsupported fields with the candidate.
4. Set career targets, seniority preferences, work arrangements and geographic preferences.
5. Analyse vacancies for responsibilities, essential/desirable skills, seniority and applicant-location eligibility.
6. Generate explainable match results, showing supported requirements separately from missing or unconfirmed evidence.
7. Prepare tailored CV and cover-letter drafts by selecting and reordering verified facts.
8. Show changes against the master CV and require candidate approval before export or application.

## Data model

The initial profile format contains:

- `identity`: display name and broad location; private contact details are deliberately excluded from the public sample.
- `career_targets`: target categories and role titles.
- `education`: institution, qualification, field, dates and completion status.
- `experience`: employer, role, dates, responsibilities and achievements.
- `projects`: project context, contribution, tools, outcomes and evidence.
- `skills`: skill name, category, optional candidate-confirmed proficiency and evidence references.
- `certifications`: credential, issuer, date and verification link where available.
- `evidence`: source type, source label and locator.
- `preferences`: seniority, work arrangements and geographic preferences.

The Python validator checks required fields, allowed categories, date formats and evidence references. It is a structural integrity check, not a fact-checking system.

## Privacy and repository rules

- Never commit a real CV, contact details, employment records, credentials, private application history or an identifiable candidate profile to the public repository.
- Public examples and tests must use clearly fictional data.
- Real candidate data must remain in a private local file or properly secured private storage. Do not collect it in the public demo.
- Private profile paths, uploads and local secrets are excluded by `.gitignore`.
- Store API keys and database credentials in environment variables or platform secrets, never in source code.
- Provide inspect, export and delete controls before treating the product as a multi-user service.
- Do not send CVs to an external AI provider or third party without explicit disclosure and consent. The initial R0 version should use local deterministic logic where practical.

## Matching and application integrity

A match result should explain supported skills, essential requirements not yet evidenced, relevant experience/projects, seniority alignment, location/work-authorisation eligibility, work-arrangement fit and uncertainty.

A match score is a prioritisation aid, not a prediction of hiring success. Missing evidence is not proof that a candidate lacks a skill; label it as unconfirmed.

Never fabricate skills, years of experience, qualifications, job titles, dates, responsibilities, achievements, references or screening answers. Preserve factual history. Require candidate approval for each final application package and any submission, using official candidate-facing routes and respecting employer/platform rules.

## Repository implementation

- `candidate_profile/validation.py`: standard-library profile structure and validation.
- `examples/sample_candidate_profile.json`: fictional demonstration profile only.
- `tests/test_candidate_profile.py`: validation tests.
- `private_data/`: reserved for local real profile data and ignored by Git.

The public repository contains no real candidate profile. The current validator does not parse a CV, verify credentials, generate a CV, or perform job matching; those are separate future capabilities.

## Delivery sequence

1. Define profile fields and privacy boundary.
2. Add a fictional sample profile and validation tests.
3. Implement private profile import/edit/export.
4. Build explainable job-to-profile matching.
5. Generate vacancy-specific CV drafts and change summaries.
6. Add cover-letter and screening-answer preparation.
7. Add per-application review and approval in the application workspace.
