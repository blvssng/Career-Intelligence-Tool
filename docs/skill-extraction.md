# Skill extraction baseline

## Purpose
Convert known technology and data-skill mentions in vacancy descriptions into structured evidence so that vacancy detail panels, matching and market insights can use the same canonical skill records.

## Evidence policy
- A skill found in the description defaults to requirement type `mentioned`.
- It is marked `required` only when nearby wording explicitly signals a requirement (for example, "required", "must-have", "essential", or "experience with").
- It is marked `preferred` only when nearby wording explicitly signals preference (for example, "preferred", "nice to have", "desirable", or "bonus").
- Explicit structured source fields override weaker description evidence.
- If a skill occurs more than once, the strongest explicit evidence is retained: required, then preferred, then mentioned.
- Unknown terms are not invented. The dictionary is versioned so its coverage can be evaluated and expanded.

## Limitations
This is a deterministic dictionary baseline, not natural-language understanding. It can miss synonyms, uncommon tools, ambiguous abbreviations and context-dependent phrases. Requirement classification is intentionally conservative. Mentioned skills do not contribute to candidate skill-fit scores; only required and preferred skills are compared. Human evaluation against labelled vacancies is required before relying on this for production ranking.

## Persistence
The pipeline stores canonical skill names and their requirement type, evidence excerpt, extraction method and version in `skills` and `job_skills`. On a source update, the extracted skill set for that job is replaced transactionally so removed skills do not remain as stale evidence.
