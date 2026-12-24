# NCAA Scouting — Complete Implementation Package

This package is a planning/specification artifact for the NCAA scouting platform. It is **not** a copy of the user's local source-code repository: the local Windows project directory is not accessible from this chat unless uploaded.

## Included
- `registry/archetype_registry.csv`: initial taxonomy registry with archetypes grouped by family.
- `registry/archetype_registry.json`: same registry in machine-readable form.
- `specs/PRODUCT_AND_ARCHITECTURE.md`: product goals, classification model, data/evidence rules and architecture.
- `specs/IMPLEMENTATION_ROADMAP.md`: recommended build sequence and acceptance criteria.
- `tests/TEST_PLAN.md`: targeted test strategy and required invariants.

## Scope
Include all non-film-dependent archetype candidates, including context-dependent archetypes. Do not exclude a role merely because its data source is not yet integrated. Instead mark it `DATA_UNAVAILABLE` until the required evidence is available. Film-dependent identity claims must not be made from box-score proxies.

The registry is an initial taxonomy inventory, not 290 completed scoring specifications. Overlapping names must be reviewed and consolidated where appropriate without losing useful subtypes.

## Critical project rules
1. Preserve the existing historical/live database and never modify it as part of archetype implementation without explicit approval and a migration/backup plan.
2. Inspect the existing repository before changing code. Reuse established modules and conventions.
3. Keep archetype fit, evidence confidence, sample reliability, data coverage, and role certainty separate.
4. Support multiple compatible archetypes per player; don't force one exclusive label.
5. Do not silently impute missing metrics or treat missing data as zero.
6. Keep lower-is-better directionality explicit and apply it exactly once.
7. Normalize only within a justified comparison cohort; expose cohort definitions.
8. Require minimum sample thresholds and expose the actual sample.
9. Preserve the current 3-and-D preset unless a separately justified design change is approved.
10. Do not tune weights to force a named player to a target rank.
11. Distinguish box-score measurable, contextual/play-by-play measurable, and film-validated claims.
12. A code test passing does not establish that the Streamlit UI works; validate both.
