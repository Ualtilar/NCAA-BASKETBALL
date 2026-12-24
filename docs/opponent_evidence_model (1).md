# Opponent-adjusted evidence model

## Purpose

Opponent quality changes how much evidentiary weight a player's production receives. It does not rewrite box-score statistics and does not silently change archetype fit scores.

The current implementation uses the project's same-season, pregame team ratings derived from ESPN team box scores. It does **not** use KenPom rankings because no historical KenPom rating dataset is included in this source archive. The architecture ranks each opponent against the Division I teams with valid pregame ratings on that date.

## Skill-specific opponent resistance

- Scoring and shooting: opponent defensive efficiency and opponent effective field-goal percentage allowed.
- Assists and assist-to-turnover: opponent defensive efficiency and opponent effective field-goal percentage allowed.
- Offensive rebounds: opponent defensive rebound percentage.
- Defensive rebounds: opponent offensive rebound percentage.
- Total rebounds: both opponent offensive and defensive rebounding rates.
- Steals: opponent turnover rate; a low opponent turnover rate represents stronger ball security and a more difficult steal environment.
- Blocks: opponent offensive efficiency and effective field-goal percentage.
- Skills without a defensible corresponding rating remain without an opponent-difficulty score. The model does not substitute an unrelated team statistic merely to fill a field.

## Ranking curve

Opponent ratings are ranked independently for each rating category, using only teams with a valid value available before the player's game. The full team universe comes from the season schedule, including teams that have not yet accumulated a usable rating. The rated-team percentile is projected onto the 365-team Division I scale, and its influence is shrunk toward neutral according to the fraction of the league with usable ratings. This prevents a small early-season rated population from making its lowest-ranked team look like a top-10 national opponent. Rank positions are deliberately soft-capped:

- 1–50: strongest differentiation.
- 51–100: reduced differentiation.
- 101–200: further compression.
- 201 onward: strongly compressed, with a nonzero floor.

This reflects the product decision that distinctions among elite opponents matter more than fine-grained distinctions among the weakest teams. It is an ordinal weighting curve, not an empirically calibrated probability.

## Rating maturity and leakage prevention

Pregame opponent ratings use only completed games from the same season strictly before the target game date. Same-date games and future games are excluded. Opponent ranks are calculated against the same pregame date's available team ratings.

Opponent rating difficulty is shrunk toward neutral (0.50) based on both the opponent's prior-game count, using `games_played / (games_played + 10)`, and league-wide rating coverage. This prevents a one-game early-season rating or a thin league-wide ranking population from being treated as stable.

## Confidence fields

For each metric, the pipeline now reports:

- `sample_reliability`: player sample-size reliability, unchanged.
- `opponent_difficulty`: average skill-specific opponent challenge across games with both valid player observations and usable opponent ratings.
- `opponent_difficulty_sample`: number of player games with usable opponent challenge evidence.
- `evidence_confidence_index`: sample reliability multiplied by mean opponent difficulty relative to neutral (0.50), capped at 1.0, only when opponent evidence exists.

`evidence_confidence_index` is an explainable comparative index, **not a calibrated probability**. A neutral opponent leaves sample reliability unchanged; tougher opponents raise the index, while weaker opponents lower it. Missing opponent context stays missing; it is not converted to zero and does not reduce data coverage. Raw metrics, normalized metric percentiles, and archetype fit scores remain unchanged by this contextual evidence layer.

## Current limitations

1. This release uses in-house season-to-date team ratings, not KenPom rankings. Adding licensed historical KenPom data can improve opponent-strength coverage and provide an external rating signal.
2. Defensive pressure, shot-location/rim protection, pace, matchup assignments, and player-specific matchup difficulty are not fully represented by the available team ratings.
3. The ordinal curve and evidence index are transparent initial heuristics. They need historical backtesting against future player performance and expert scouting judgments before being interpreted as calibrated confidence.
