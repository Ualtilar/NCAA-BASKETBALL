# NCAA Scouting Engine — Engineering Handoff

Review date: 2026-12-22  
Evaluation season: 2026-27  
Player-audit export requested cutoff: 2026-12-21  
Player-audit export actual data end: **2026-12-15**

## Executive status

The supplied source archive and the complete compressed player audit dataset were inspected. The 2.37 GB uncompressed player dataset was processed player-by-player (5,626 players) to avoid loading it all into memory. The supplied player export is not a valid December 21 benchmark snapshot: its `cutoff_date` says December 21, but its `data_end_date` says December 15. Therefore, all player rankings below are provisional and must not be treated as final December 21 calibration.

No production database was included or modified. The real-season database integration test cannot run until `data/unified_scouting.db` is available.

## Engineering changes

Backups of the original versions are under `backups/pre_change/`.

1. `analytics/archetype_engine/pipeline.py`
   - `_metric_values` now falls back to `raw_features.averages.minutes_per_game` when a legacy feature export omits `minutes_per_game` from `raw_features.metrics`.
   - The minimum sample-reliability setting is now passed through to the specialized 3-and-D evaluator.

2. `analytics/archetype_engine/app_profiles.py`
   - Pass-First Point Guard position cohort now accepts `G`, `PG`, and `SG` rather than only `G`.
   - Scoring Guard is restricted to guard position labels and has a 15 MPG minimum.
   - Two-Way Big is restricted to forward/center position labels.
   - Scoring Guard now includes points per game and free-throw attempts per game, rather than relying only on points per 40 and omitting free-throw pressure.
   - Two-Way Big now includes scoring volume and playmaking in addition to rebounding, blocks, efficiency, and turnover control.
   - The specialized 3-and-D evaluator remains active when the Streamlit app passes customized slider weights.

3. `analytics/archetype_engine/scoring.py`
   - Missing metric reliability now defaults to `0.0`, not `1.0`. Unknown reliability is no longer treated as perfect reliability.

4. `analytics/archetype_engine/feature_engine.py` and `analytics/archetype_engine/three_and_d_wing.py`
   - Per-40 season aggregates and minutes-per-game exposure now require positive minutes; a `MIN=0` row cannot add production without adding playing-time exposure.
   - The feature builder retains original box-score totals and also emits `totals_with_minutes` for rate-based scouting.
   - It reports `anomaly_counts` for non-DNP zero-minute records and those with nonzero statistics, rather than silently relabeling them as DNPs.
   - The specialized 3-and-D evaluator uses positive-minute totals and game samples for its per-40 rates, shooting percentages, and participation gates.
   - The specialized evaluator enforces both the shared minimum overall sample-reliability and minimum data-coverage thresholds.

5. `app.py`
   - Added a minimum sample-reliability control, default `0.35`, and passes it into the evaluator. With the default 10-game shrinkage, a five-game sample has reliability 0.333 and is filtered from the shortlist; set the control to zero to retain exploratory candidates.

6. Regression tests were added/updated under `tests/archetype_engine/` and `analytics/archetype_engine/test_three_and_d_wing.py`.

7. `data/backtest/config.json`
   - `dataset_version` updated to `2026-12-21` after verifying that `games.jsonl` and `games_enriched.jsonl` each contain 30,326 records, have identical game-ID sets, and end at `2026-12-22T02:30Z` (December 21, 8:30 PM Central).

## Player dataset audit

The compressed `pass_first_audit_dataset.json.gz` expands to approximately 2.37 GB. It contains 5,626 players and reports:

- Season: `2026-27`
- Requested cutoff metadata: `2026-12-21`
- Actual data end: `2026-12-15`
- Completed games in its enrichment snapshot: 1,860
- Player records: 5,626

The player export has no `assist_percentage` metric values and no `assist_percentage` ratio sample counts for any player. It also stores `minutes_per_game` in `averages`, not `metrics`. The compatibility fallback fixes the latter. The former cannot be reconstructed from this export alone because the required team-level field-goal/minutes context is absent; rebuild the feature dataset from the unified database after refreshing the source data.

The two backtest JSONL files are internally aligned:

- `games.jsonl`: 30,326 rows
- `games_enriched.jsonl`: 30,326 rows
- Game-ID sets: identical
- Latest record: `2026-12-22T02:30Z` (December 21 Central)

The player audit export and the game-enrichment dataset are different snapshots. Do not combine them and label the result December 21.

## Provisional December 15 ranking results

Evaluation settings for the general evaluators: minimum coverage 0.50, minimum reliability 0.35, minimum metric sample 5, shrinkage 10 games. The 3-and-D evaluator uses its own eligibility gates plus the shared minimum-reliability threshold.

### Pass-First Point Guard

The official profile returns **zero eligible players** because assist percentage is absent and is a required hard filter. The diagnostic ranking below temporarily removes only that hard filter; it is not an official result.

- Evaluated: 3,215 guards
- Diagnostic eligible: 29
- Diagnostic benchmark overlap: 7/10 in Top 10; 9/10 in Top 20
- Diagnostic coverage: 0.80 for ranked players
- Diagnostic reliability: min 0.468, median 0.514, max 0.545

Diagnostic Top 10:

1. Jeremy Fears Jr. — 71.38
2. Brock Harding — 69.98
3. Donovan Dent — 69.17
4. Quinn Ellis — 63.81
5. Naithan George — 62.08
6. Roger Fabrega Urpina — 58.19
7. Niccolo Moretti — 57.25
8. Dellquan Warren — 55.92
9. Pace Prosser — 53.11
10. Jaland Lowe — 50.79

Benchmark ranks: Fears 1, Harding 2, Dent 3, George 5, Ellis 4, Warren 8, Fabrega 6, Medley 13, Phipps 23, Terrell 17.

### Scoring Guard

- Evaluated: 3,215 guards
- Eligible: 1,559
- Benchmark overlap: 2/10 in Top 10; 4/10 in Top 20
- Reliability: min 0.365, median 0.500, max 0.583
- Coverage: min 0.80, median 0.90, max 0.90

Top 10:

1. John Mobley Jr. — 73.92
2. Ben Hammond — 73.33
3. Daniel Freitag — 73.26
4. Will Davies — 73.11
5. Jalen Haynes — 72.91
6. Jaylen Smith — 72.84
7. Josiah Lake II — 72.80
8. Joey Chammaa — 72.68
9. Dior Johnson — 72.64
10. Jackson Hicke — 72.51

Benchmark ranks: Dior 9, Larry Johnson 142, Jake Hall 100, Andrej Stojaković not present, Jalen Haynes 5, Roman Domon 112, Mason Falslev 14, Tim Ibukunoluwa 18, Zyree Collins 169, Kam Sanders 95.

### 3-and-D Wing

- Evaluated: 5,626
- Eligible: 861
- Benchmark overlap: 2/10 in Top 10; 4/10 in Top 20
- Reliability: min 0.705, median 0.826, max 1.000
- Coverage: 1.000 for eligible players

Top 10:

1. Caleb Holt — 84.83
2. Tyler Tanner — 81.89
3. Tounde Yessoufou — 80.24
4. Ethan Brown — 79.78
5. Matthew Willenborg — 79.50
6. TJ Power — 79.46
7. Thijs De Ridder — 79.26
8. Quentin Coleman — 78.92
9. Paul McNeil Jr. — 78.57
10. Mackenzie Mgbako — 77.98

Benchmark ranks: Jaden Jackson 171, Paul McNeil Jr. 9, Pryce Sandfort 17, Thomas Haugh 391, Tyler Tanner 2, Kashie Natt 18, Jaylen Crocker-Johnson 41, Braylon Mullins 261, Oziyah Sellers 441, Miles Byrd ineligible. Miles Byrd's supplied audit stats show 24.7% three-point shooting, below the evaluator's 30% minimum shooting gate.

The evaluator's defensive statistics are activity proxies only. They do not verify perimeter-defense impact; film assessment remains necessary.

### Two-Way Big

- Evaluated: 2,391 forwards/centers
- Eligible: 1,644
- Benchmark overlap: 3/10 in Top 10; 5/10 in Top 20
- Reliability: min 0.369, median 0.487, max 0.583
- Coverage: min 0.85, median 1.00, max 1.00

Top 10:

1. Motiejus Krivas — 72.52
2. Brandon Benjamin — 71.15
3. Michael Ruzic — 70.56
4. Luigi Suigo — 69.75
5. Evan Ramsey — 69.63
6. William Berg — 69.10
7. Dylan James — 68.44
8. Baye Ndongo — 67.94
9. Malachi Moreno — 67.94
10. Chris Tadjo — 67.29

Benchmark ranks: Krivas 1, Moreno 9, Heimbrodt 55, Wessler 43, Bidunga 24, Suigo 4, Ngongba 16, Johann Grünloh not present, Chinyelu 32, Thiam 14.

## Benchmark/data discrepancies

The supplied benchmark statistics are dated December 21, while the player audit data ends December 15. Examples include:

- Jeremy Fears Jr.: audit export 9.00 APG and 3.81 AST/TO; prior benchmark evaluation cited 9.25 APG and 3.70 AST/TO.
- Naithan George: audit export 7.55 APG; benchmark cited approximately 8.15 APG.
- Dior Johnson: audit export 27.0 PPG; benchmark cited 25.5 PPG.
- Jaden Jackson: audit export 4.09 3PM/G; benchmark cited 4.25 3PM/G.

These differences are consistent with different data windows and mean the rankings are not a valid final December 21 comparison. Andrej Stojaković and Johann Grünloh do not appear in this player export. Miles Byrd is present but fails the 3-and-D minimum three-point-percentage gate.

## Tests and validation

Executed successfully:

- `192 passed` before the final specialized-evaluator reliability-threshold regression was added.
- Final targeted suite: **200 passed**.
- `python -m compileall -q app.py analytics/archetype_engine tests/archetype_engine`: passed.

The final test command was:

```powershell
$env:PYTHONPATH = (Get-Location).Path
python -m pytest -q tests/archetype_engine --ignore=tests/archetype_engine/test_real_season_integration.py analytics/archetype_engine/test_three_and_d_wing.py
```

Not executed successfully due to unavailable project components:

- `tests/archetype_engine/test_real_season_integration.py` requires `data/unified_scouting.db`, which was not uploaded.
- `tests/test_dnp_exclusion.py` and `tests/test_game_data_completeness.py` cannot collect from this archive because the `database` and `collectors` packages are absent.

## Required next validation on the user's machine

1. Extract this updated archive into the project root, merging/overwriting the included files.
2. Rebuild the 2026-27 player feature dataset from `data/unified_scouting.db` and the refreshed `data/backtest/games_enriched.jsonl` with cutoff `2026-12-21`.
3. Confirm `assist_percentage` is populated and its metric sample counts are nonzero for valid primary creators.
4. Run the real-season integration test and the full project test suite.
5. Re-run all four archetypes and accept/reject the provisional weight changes using the same December 21 snapshot as the supplied benchmarks.

No production database writes or migrations were performed in this review.
