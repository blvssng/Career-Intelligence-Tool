# Experience-level inference

The ingestion pipeline now fills an unspecified experience level only when a clear, unambiguous level phrase appears in the vacancy title or description.

Supported levels: internship, graduate, entry, junior, associate, intermediate, senior, lead, principal and manager.

## Evidence rules
- A source-provided canonical experience level takes precedence.
- Recognised aliases such as "entry level" and "mid-level" are normalised.
- If exactly one distinct level appears in the title/description, it is inferred.
- If conflicting levels appear, or no clear phrase is present, the value remains `unspecified`.
- Years-of-experience thresholds are not guessed. A later version should use explicit years only after a documented policy and labelled evaluation.

This is deterministic text evidence, not a judgement of a candidate's actual seniority. The value is stored with the vacancy and can be reviewed against its original source.
