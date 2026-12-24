# Product and Technical Architecture

## Product objective
Build an evidence-backed NCAA Division I player discovery and scouting platform for agencies, agents and evaluators. It should identify role fit, explain why a player fits, show limitations and uncertainty, and support agency-configurable scouting priorities.

## Classification model
A player may have:
- primary archetype;
- secondary archetypes;
- offensive archetypes;
- defensive archetypes;
- positional archetypes;
- tactical/system archetypes;
- situational archetypes;
- developmental/trajectory tags.

These are multi-label, time-aware classifications, not mutually exclusive permanent identities. Store season/cutoff, role context, evidence window and model version.

## Evidence tiers
- Tier A — box-score measurable: supported by available player-game statistics, with explicit sample requirements.
- Tier B — context/play-by-play measurable: requires possession, event, lineup, matchup or action-level evidence.
- Tier C — film validation required: cannot be established reliably from current box-score or play-by-play proxies alone.

The requested scope includes Tier A and Tier B. Tier C-only archetypes are excluded as scoring classifications. Film may still be recommended as follow-up validation for any player.

## Required separation of concepts
- Fit score: estimated match to the archetype's role definition.
- Evidence confidence: strength/quality of evidence supporting the classification.
- Sample reliability: statistical stability based on sample size and opportunity.
- Data coverage: proportion of required evidence actually available.
- Role certainty: confidence that observed production corresponds to the proposed basketball role.

Never combine these into one opaque confidence number. Display each separately.

## Metric specification
Every scoring archetype must define:
- metrics and definitions;
- metric direction (higher/lower/target range);
- transformations and percentile cohort;
- weights and normalization rules;
- availability/missing-data behavior;
- opportunity denominator (per game, per 40, per possession, rate, percentage);
- minimum games/minutes/attempts/possessions;
- sample-reliability treatment;
- position/role cohort;
- eligibility/exclusion rules;
- validation tests and known limitations.

## Scoring invariants
1. Apply lower-is-better inversion exactly once.
2. Do not equate missing values with zero.
3. Renormalize weights only over available eligible metrics, and report effective weights.
4. Renormalize category weights only over available eligible categories, and report effective weights.
5. The displayed contribution table must mathematically reconcile to the evaluator's category and overall scores.
6. Reliability shrinkage must be applied in one authoritative layer, not separately in evaluator and UI.
7. Percentile direction, cohort size, rank population and eligibility cutoff must be visible.
8. Tie handling and rank population must be deterministic and documented.

## Architecture
Use a declarative archetype registry and shared scoring engine rather than one bespoke engine per archetype. Archetype-specific modules should be reserved for genuinely different logic. Suggested layers:
1. Registry/schema validation.
2. Data adapters and metric computation.
3. Cohort construction and percentile normalization.
4. Eligibility/sample gates.
5. Shared metric scoring.
6. Category scoring and aggregation.
7. Multi-label compatibility and conflict resolution.
8. Evidence/confidence calculation.
9. Reporting and explanation.
10. UI presentation and filters.

## Data dependency handling
Each archetype must declare required data sources. Examples:
- box-score: player-game stats;
- play-by-play: event sequence, possession and action tagging;
- lineup/context: on-court lineups, opponent, teammates and role;
- tracking/video: spatial/action evidence (not assumed available).

If data is absent, return `DATA_UNAVAILABLE` or `INSUFFICIENT_EVIDENCE`, not a fabricated score.

## Position and role normalization
Support configurable comparison cohorts (overall D-I, position group, role group, size/role group) only when defensible. Always show the cohort and its population. Test whether normalization introduces bias or unstable small cohorts. Never switch cohorts silently.

## Agency customization
Allow agencies to configure:
- role definitions and weights;
- metric priorities;
- positional cohorts;
- minimum sample requirements;
- season/cutoff;
- exclusion filters;
- report emphasis.

Presets must be versioned and reproducible. A saved report must preserve the exact configuration used.

## Report contract
Every report should include:
- player identity/team/season/cutoff;
- archetype and fit score;
- rank and exact comparison population;
- eligibility status;
- metric evidence (raw value, sample, percentile, direction, reliability);
- category scores and effective weights;
- evidence confidence, sample reliability and data coverage separately;
- strengths and limitations;
- verified facts vs inference;
- missing evidence and film questions;
- verdict and recommended follow-up.

## Current 3-and-D issue context
The current 3-and-D evaluator should remain stable while its UI evidence table is audited. The preset has shooting, defensive activity and ball-security categories. The current concern involved displayed metric/category weights and contribution reconciliation, plus historical score/rank discrepancies (73.6/#42 versus 73.3/#53; a later independent export analysis reported a true preset score of 71.96 and rank #42 among 861 eligible wings). Do not assume these values share the same data snapshot, cohort or configuration. Reproduce from a fixed export, cutoff, preset version and eligible population before drawing conclusions.
