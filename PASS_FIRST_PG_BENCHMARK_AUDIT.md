# Pass-First Point Guard benchmark audit

## Snapshot examined

- Season: `2026-27`
- Requested cutoff: `2026-12-21`
- Actual last game date in the uploaded feature export: **2026-12-15**
- Data start date: `2026-11-01`
- Completed enriched games: `1,860`
- Players in export: `5,626`

**Freshness limitation:** the cutoff metadata says December 21, but the export contains no games after December 15. The benchmark statements supplied for December 21 therefore cannot be fully validated against this snapshot.

## Assist percentage reconstruction

The uploaded feature export did not contain assist percentage. It did contain player-game assists, field goals made, minutes, and the player rows needed to reconstruct team totals.

The patch calculates the standard box-score estimate:

`AST% = 100 × AST / (((MP / (Team MP / 5)) × Team FGM) − FGM)`

- Team FGM is summed from the team's player-game box scores.
- Team MP is reconstructed from player minutes and rounded to the nearest 25-minute team total (200 regulation minutes, 225 for one overtime, etc.).
- A team-game is accepted only when the observed team minutes are within two minutes of that expected total and at least five player rows contribute minutes and field goals.
- The season AST% is calculated from total assists divided by total potential assists, not by averaging game percentages.

On the uploaded snapshot, this method produced:
- 3,708 valid team-game groups out of 3,718 observed groups.
- 39,468 valid player-game AST% observations.
- 5,113 players with a season AST% value.

This is a reconstructed box-score estimate, not an official on-court tracking value.

## Updated preset

The patched Pass-First Point Guard preset uses:

| Metric | Weight |
|---|---:|
| Assist percentage | 20% |
| Assists per game | 30% |
| Assist-to-turnover ratio | 15% |
| Assists per 40 minutes | 30% |
| Turnovers per 40 minutes | 5% |

Default qualification filters:
- ESPN position group `G` (guard; the source does not distinguish PG from SG).
- At least 15 minutes per game.
- At least 6 assists per game.
- At least 30% estimated assist percentage.

The filters create a high-volume guard/primary-creator proxy. They do not prove that a player is the team's actual point guard; role still needs film or richer role data.

The comparison population now obeys the same position and hard-filter rules as the evaluated profile. This prevents players who cannot qualify from distorting the percentile population.

## Result on the uploaded snapshot

Evaluation settings: 5-game minimum, 10-game shrinkage, 50% minimum metric coverage.

| Rank | Player | Fit |
|---:|---|---:|
| 1 | Jeremy Fears Jr. | 72.09 |
| 2 | Brock Harding | 70.08 |
| 3 | Donovan Dent | 68.05 |
| 4 | Naithan George | 63.08 |
| 5 | Quinn Ellis | 58.66 |
| 6 | Cian Medley | 53.49 |
| 7 | Roger Fabrega Urpina | 53.33 |
| 8 | Dellquan Warren | 52.63 |
| 9 | Niccolo Moretti | 52.37 |
| 10 | David Terrell Jr. | 51.52 |

This matches 9 of the 10 names in the supplied benchmark. The first five match the benchmark order exactly. Cian, Roger, and Dellquan appear in a different order.

Styles Phipps is rank 19 in this model on the uploaded snapshot. His snapshot values are:
- 6.10 assists per game
- 40.13% estimated AST%
- 2.77 assist-to-turnover ratio
- 8.75 assists per 40

Among players with at least 15 MPG and five games, the uploaded snapshot places Styles 18th in estimated AST%. That does not support the benchmark's stated top-eight AST% and 3.0+ assist-to-turnover figures. Niccolo Moretti ranks ahead of him on the current box-score data.

Dellquan Warren's uploaded snapshot also differs from the benchmark: 9.21 assists per 40, rather than over 10.

A systematic 5-percentage-point weight sweep did not find a defensible linear weighting that put all ten supplied names into the top ten. The patch does not add player-name bonuses or force the benchmark.

## Additional code correction

`pipeline.py` contained two `evidence_confidence_method` entries in the same result update. The later entry incorrectly described a confidence calculation that the current code does not perform. The patch removes the contradictory entry and keeps sample reliability, data coverage, and opponent context separate.

## Tests

- 175 tests passed across the archetype-engine test files, excluding the real-season integration test that requires the omitted local database and enrichment file.
- 11 additional 3-and-D evaluator tests passed.
- Total: **186 passed**.

## Applying the patch

Extract this ZIP into the project root:

`C:\Users\Umut\Desktop\NCAA Scouting`

Allow the files to merge/overwrite. The ZIP contains only the modified engine modules, the corresponding tests, and this audit.

Then run:

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests\archetype_engine\test_feature_engine.py tests\archetype_engine\test_metric_registry.py tests\archetype_engine\test_pipeline.py tests\archetype_engine\test_profile_builder.py tests\archetype_engine\test_season_player_features.py
```

No database migration is required. Assist percentage is recalculated from the existing player-game records when season features are built.

Before treating the benchmark as final, regenerate the season enrichment export through December 21 and rerun the ranking. In particular, recheck Styles Phipps and Dellquan Warren against the updated games.
