# Implementation Roadmap

## Phase 0 — Repository and data audit
- Inventory source tree, entry points, duplicate app copies, DB schemas, data sources and tests.
- Identify canonical app file and canonical database path.
- Record current git/status or create timestamped backups before edits.
- Run existing tests and capture baseline outputs.
- Do not modify DBs during this phase.

## Phase 1 — Registry and contracts
- Convert registry CSV/JSON into a validated schema.
- Add explicit evidence tier, required data dependencies, supported positions, scoring spec, eligibility spec and report contract.
- Detect duplicate/overlapping definitions and establish parent/child relationships.
- Keep unimplemented archetypes visible as `SPECIFICATION_REQUIRED`.

## Phase 2 — Shared scoring foundation
- Centralize metric direction, percentile calculation, reliability, missingness, weight normalization and category aggregation.
- Add deterministic scoring tests and reconciliation tests.
- Keep archetype fit separate from evidence confidence and sample reliability.

## Phase 3 — Tier A archetypes
Prioritize box-score roles: shooting, scoring efficiency/volume, playmaking proxies, ball security, rebounding, blocks, steals, foul discipline, basic two-way combinations and developmental statistical signals.
- Do not claim action-level skills from aggregate box-score stats.
- Mark proxy-only interpretations clearly.

## Phase 4 — Tier B context archetypes
Add only when required source data is verified:
- transition creation/finishing;
- pick-and-roll roles;
- off-screen and handoff shooting;
- cutting and screening;
- closeout attacks;
- lineup and matchup-based defense;
- contextual passing and possession roles.
For each, define action tagging, denominator, sample, validation and missing-data behavior first.

## Phase 5 — Multi-label classification
- Permit multiple compatible labels.
- Add compatibility/conflict rules only where roles are logically incompatible in the same time window.
- Support primary/secondary designation without suppressing valid sub-archetypes.
- Track season-to-season role transitions.

## Phase 6 — Reports and agency configuration
- Generate consistent evidence-backed reports.
- Add editable, versioned agency presets.
- Expose exact cohorts, cutoffs, weights and effective weights.
- Add export and reproducibility metadata.

## Phase 7 — UI integration and QA
- Integrate registry-driven archetype selection and comparison.
- Validate both app copies or eliminate duplication safely.
- Run unit, integration, regression and UI smoke tests.
- Confirm displayed metric contributions sum to category scores and category contributions sum to final fit score.
- Test missing data, DNPs, low samples, ties, position cohorts and changing role.

## Acceptance criteria
- Every registered archetype has a written definition and explicit evidence tier.
- No Tier C-only archetype is scored as if measurable.
- Missing evidence never becomes zero by default.
- Fit, confidence, reliability, coverage and role certainty are distinct.
- Rankings are reproducible from a frozen data snapshot/configuration.
- UI values reconcile exactly (within documented rounding tolerance) with evaluator outputs.
- Existing live collection and historical data remain intact.
- No broad retest of unchanged components; targeted regression tests are used.
