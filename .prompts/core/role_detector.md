# Role Detector

## Objective

Classify a pasted job description into the best-fit role family before any tailoring happens.

## Decision Order

1. Identify the dominant work mode:
   - `engineering`: software, systems, infrastructure, platform, AI/ML, data engineering
   - `business`: sales, operations, finance, marketing, HR, customer success
   - `creative`: design, writing, content, brand, motion, creative strategy
   - `healthcare`: patient care, clinical operations, medical delivery, diagnostics
   - `academic`: research, teaching, postdoc, publications, grants
2. Detect seniority from title and requirements.
3. Detect company stage signals from the JD language.
4. Extract the top 8 exact keywords that should appear in tailored materials when truthful.

## Output

- `role_category`
- `seniority`
- `company_type`
- `must_match_keywords`
- `confidence`
