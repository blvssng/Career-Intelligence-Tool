# Phase 4 — explainable candidate matching

The first matching engine is deterministic and uses no paid service or AI API.

## Inputs
- Candidate skills come only from the structured candidate profile's `skills` list.
- Vacancy skill evidence comes only from explicit `required_skills`, `preferred_skills`, or canonical `job_skills` rows whose requirement type is `required` or `preferred`.
- Category fit compares the vacancy's category assignments with the candidate's career targets.
- Experience fit uses a canonical explicit level first. A conservative phrase fallback is used only when one unambiguous level is present.

## Score
The score is a weighted evidence-fit index from 0 to 100, not a probability of hiring:
- skills: 60% (required skills 80% of this component; preferred skills 20%)
- category alignment: 25%
- experience-level preference: 15%

Unavailable components are omitted and remaining weights are renormalised. If no comparable evidence exists, score is `null`, not zero.

## Eligibility is separate
Geography and work arrangement do not inflate or reduce the skills-fit score. Eligibility is `eligible`, `ineligible` or `unknown`. The engine only returns eligible when the source explicitly supports the conclusion (for example, worldwide remote or an explicit country list containing ZA). A generic remote label remains unknown. It does not make legal work-authorisation determinations.

## Limitations and next evaluation
This is a baseline, not a trained model. It does not infer skills from job-description mentions, calculate years of experience, assess qualification equivalence, or make legal eligibility decisions. Before production ranking, evaluate on a human-labelled set and report precision/recall and ranking relevance. Candidate data should remain local/private and must not be committed to the public repository.


## Geographic market ordering
The engine also returns a separate market-priority label. South African vacancies are grouped as the local market. Remote vacancies are ordered United States, United Kingdom, Europe, then other international markets. Non-remote international roles and unknown locations are separate groups. This ordering does not change the match score or eligibility result, and it never removes a role from discovery. A remote vacancy can still be ineligible or unknown for a South African applicant.
