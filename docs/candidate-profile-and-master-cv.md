# Candidate Profile and Master CV Design

## Purpose

Career Intelligence will use one structured candidate profile as the source of truth for job matching and application-document preparation. A master CV is the human-readable representation of that profile; it is not a collection of separate, conflicting CVs.

The candidate controls the facts stored in the profile and reviews every tailored document before use.

## Core workflow

1. **Build the master profile.** Capture contact details, location, work authorisation, education, qualifications, work history, projects, skills, tools, certifications, languages and verified achievements.
2. **Record evidence.** Where possible, link each skill or achievement to a role, project, qualification or other candidate-provided evidence. Record proficiency and experience level only when the candidate confirms them.
3. **Set job preferences.** Store target career areas, seniority, preferred work arrangements, salary expectations if supplied, and geographic preferences. South African vacancies remain a dedicated market. International remote eligibility must be explicit.
4. **Analyse a vacancy.** Extract essential and desirable requirements, responsibilities, seniority, work arrangement and applicant-location restrictions.
5. **Prepare a tailored version.** Select and reorder relevant verified experience and skills. Tailoring may change emphasis, wording and order, but must not create or inflate qualifications, job titles, dates, responsibilities, tools or outcomes.
6. **Show the changes.** Provide a comparison against the master CV, identify any requirement not supported by the profile, and flag information the candidate needs to confirm.
7. **Candidate approval.** The candidate reviews and exports the tailored CV and any cover letter. No application is submitted merely because a document was generated.

## Data model

The candidate profile should be stored separately from public vacancy data and include:

- candidate_identity: name and contact details supplied by the candidate.
- candidate_location: country/city and work-authorisation information supplied by the candidate.
- education: institution, qualification, field, dates and completion status.
- experience: employer/project, role, dates, responsibilities and achievements.
- projects: project name, context, contribution, tools, outcomes and evidence.
- skills: skill name, category, candidate-confirmed proficiency and evidence references.
- certifications: issuer, credential, date and verification link where available.
- preferences: target roles, categories, seniority, locations and work arrangements.
- document_versions: generated CV/cover-letter versions, vacancy reference, creation time and candidate approval status.

Do not store sensitive information that is not necessary for matching or application preparation. Do not infer protected or sensitive personal characteristics.

## Privacy and repository rules

- Never commit the candidate's real CV, contact details, employment records, credentials or private application history to the public GitHub repository.
- Keep real candidate data in a private local file, private database or properly secured application storage. The implementation must choose and document one storage method before collecting real data.
- Add private-data paths and local secret files to .gitignore; keep a safe example profile with fictional data for tests and demos.
- Store API keys and database credentials in environment variables or platform secrets, never in source code.
- Provide a way to inspect, export and delete candidate data before treating the product as a multi-user service.
- Do not send a CV to an external AI provider or third party without explicit disclosure and user consent. The initial R0 version should use local deterministic logic for profile structuring and document assembly where practical.

## Matching rules

A match result should explain:
- skills supported by the candidate profile;
- essential requirements not yet evidenced;
- relevant experience and projects;
- seniority alignment;
- location and work-authorisation eligibility;
- work-arrangement fit; and
- any missing or uncertain information.

A match score is a prioritisation aid, not a prediction of hiring success. Missing evidence is not proof that the candidate lacks a skill; it should be labelled as unconfirmed.

## Application integrity

- Use only candidate-confirmed facts.
- Never fabricate skills, years of experience, qualifications, job titles, achievements, references or screening answers.
- Preserve factual dates and employment history.
- Mark generated wording for candidate review.
- Require candidate approval for each final application package and any submission.
- Use official candidate-facing application routes and respect each employer/platform's rules.

## Delivery sequence

1. Define the profile fields and privacy boundary.
2. Add fictional sample profile data and validation tests.
3. Implement profile import/edit/export without committing real data.
4. Build explainable job-to-profile matching.
5. Generate vacancy-specific CV drafts and change summaries.
6. Add cover-letter and screening-answer preparation.
7. Add per-application review and approval in the application workspace.

## Current status

This document defines the intended behaviour. Candidate-profile storage, CV parsing, matching, tailoring and document export are not yet implemented. Real CV data should not be added to the repository.
