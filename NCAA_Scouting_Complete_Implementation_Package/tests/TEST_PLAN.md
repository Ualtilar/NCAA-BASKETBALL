# Test Plan and Regression Checklist

## Registry
- Unique IDs and names.
- Every archetype has exactly one parent family.
- Evidence tier is explicit.
- Required metrics/data dependencies are declared before activation.
- No accidental duplicate IDs.
- Unimplemented items remain discoverable but cannot rank players.

## Metric/scoring
- Higher-is-better and lower-is-better metrics.
- Direction inversion occurs exactly once.
- Missing metric is not zero.
- Zero is retained as a real observed value where valid.
- Available metric weights renormalize correctly.
- Available category weights renormalize correctly.
- Reliability adjustment is applied once.
- UI contribution rows reconcile to evaluator scores.
- Percentiles are deterministic with ties and small cohorts.

## Eligibility and samples
- Minimum games/minutes/attempts/possessions.
- DNP records excluded from played-game denominators as appropriate.
- Unknown participation status is not silently treated as played or DNP.
- Low-sample players are marked insufficient rather than misleadingly ranked.
- Eligibility population and rank population are explicitly tested.

## Classification
- One player may qualify for multiple compatible archetypes.
- Primary/secondary ordering is deterministic.
- Incompatible roles are not incorrectly forced together.
- Season changes can update archetypes without overwriting historical reports.
- Position cohort changes are explicit and reproducible.

## Data dependencies
- Missing play-by-play data yields DATA_UNAVAILABLE.
- Missing lineup/matchup data yields DATA_UNAVAILABLE.
- Box-score proxies are labeled as proxies.
- No film-dependent trait is inferred from box-score statistics.

## Reports/UI
- Raw values, sample, percentile, direction, and evidence status display correctly.
- Fit, confidence, reliability, coverage and role certainty are separate.
- Comparison population and cutoff display correctly.
- App copies stay synchronized if both remain in use.
- Streamlit smoke test confirms actual rendering.
- Exported report matches on-screen values.

## Regression discipline
Only rerun passed components when code, dependencies, configuration, data paths, schema or organization changes. Always test the affected component and its direct interfaces.
