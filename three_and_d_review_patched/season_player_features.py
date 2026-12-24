from collections import defaultdict
from datetime import date, datetime

from analytics.archetype_engine.data_adapter import (
    iter_player_game_records,
)
from analytics.archetype_engine.feature_engine import (
    aggregate_player_features,
)
from analytics.archetype_engine.season_data_loader import (
    load_season_games,
)
from analytics.archetype_engine.player_game_context import (
    PlayerGameContextBuilder,
)
from analytics.archetype_engine.contextual_feature_engine import (
    build_contextual_game_features,
)



# Explicitly verified duplicate ESPN IDs; canonical IDs are retained.
PLAYER_ID_CANONICAL = {
    "5136936": "5114448",  # Peter Dadson Jr
    "5113540": "4897268",  # Rodolfo Bolis
    "5183145": "4897309",  # Riggs Abner
    "5182905": "5105433",  # Freds Pauls Bagatskis
    "5250656": "5175369",  # Gytis Nemeiksa
}

def _date_key(value):
    if value is None:
        return None

    if isinstance(value, datetime):
        return value.date().isoformat()

    if isinstance(value, date):
        return value.isoformat()

    try:
        return datetime.fromisoformat(
            str(value).strip().replace("Z", "+00:00")
        ).date().isoformat()
    except ValueError as exc:
        raise ValueError(f"Invalid date value: {value}") from exc


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _attach_assist_percentage(players):
    """Attach standard box-score assist percentage after team totals are known.

    Team minutes are reconstructed from player minutes and rounded to the
    nearest 25-minute team total (200 regulation minutes, 225 for one OT, etc.).
    Games whose observed team minutes are more than two minutes from that
    expected total are excluded from this derived metric.
    """
    team_games = {}

    for player in players:
        for game in player["raw_features"]["game_features"]:
            if game.get("data_quality") == "EXPLICIT_DNP":
                continue

            team_key = game.get("_team_key")
            game_id = str(game.get("game_id"))
            if not team_key or game_id in ("None", ""):
                continue

            key = (team_key, game_id)
            totals = team_games.setdefault(key, {
                "team_field_goals_made": 0.0,
                "team_minutes_observed": 0.0,
                "field_goal_records": 0,
                "minute_records": 0,
            })

            field_goals_made = game.get("field_goals_made")
            minutes = game.get("minutes")

            if _is_number(field_goals_made):
                totals["team_field_goals_made"] += field_goals_made
                totals["field_goal_records"] += 1

            if _is_number(minutes) and minutes > 0:
                totals["team_minutes_observed"] += minutes
                totals["minute_records"] += 1

    for player in players:
        raw_features = player["raw_features"]
        metrics = raw_features["metrics"]
        total_assists = 0.0
        total_potential_assists = 0.0
        valid_games = 0

        for game in raw_features["game_features"]:
            game["assist_percentage"] = None
            game["assist_percentage_denominator"] = None

            if game.get("data_quality") == "EXPLICIT_DNP":
                continue

            team_key = game.get("_team_key")
            game_id = str(game.get("game_id"))
            totals = team_games.get((team_key, game_id))

            assists = game.get("assists")
            field_goals_made = game.get("field_goals_made")
            minutes = game.get("minutes")

            if (
                totals is None
                or not _is_number(assists)
                or not _is_number(field_goals_made)
                or not _is_number(minutes)
                or minutes <= 0
                or totals["field_goal_records"] < 5
                or totals["minute_records"] < 5
            ):
                continue

            team_minutes = round(totals["team_minutes_observed"] / 25.0) * 25.0
            if team_minutes < 200 or abs(
                totals["team_minutes_observed"] - team_minutes
            ) > 2:
                continue

            potential_assists = (
                (minutes / (team_minutes / 5.0))
                * totals["team_field_goals_made"]
                - field_goals_made
            )
            if potential_assists <= 0:
                continue

            game["assist_percentage"] = (
                100.0 * assists / potential_assists
            )
            game["assist_percentage_denominator"] = potential_assists
            total_assists += assists
            total_potential_assists += potential_assists
            valid_games += 1

        metrics["assist_percentage"] = (
            100.0 * total_assists / total_potential_assists
            if total_potential_assists > 0 else None
        )
        raw_features["ratio_sample_counts"]["assist_percentage"] = valid_games
        performance_games = raw_features.get("games_with_performance_data", 0)
        raw_features["metric_coverage"]["assist_percentage"] = (
            valid_games / performance_games if performance_games else 0.0
        )

        for game in raw_features["game_features"]:
            game.pop("_team_key", None)


def build_season_player_features(
    season,
    db_path=None,
    enrichment_path=None,
    cutoff_date=None,
):
    """
    Build raw and contextual player features for exactly one season.

    Only completed games present in the season enrichment dataset
    are included. The database is accessed read-only.
    """
    if not season:
        raise ValueError("A season must be specified")

    season_games = load_season_games(
        season,
        path=enrichment_path,
    )

    cutoff_key = _date_key(cutoff_date) if cutoff_date is not None else None

    if cutoff_key is not None:
        season_games = [
            game for game in season_games
            if _date_key(game.get("game_date")) is not None
            and _date_key(game.get("game_date")) <= cutoff_key
        ]

    if not season_games:
        raise ValueError(f"No completed enriched games for season {season}")

    context_builder = PlayerGameContextBuilder(
        season_games,
        season,
    )

    season_game_ids = set(context_builder.games_by_id)

    # Restrict the database scan to this season's actual date range. The
    # unified database spans multiple seasons and is several gigabytes;
    # scanning the entire history for every app evaluation is unnecessary.
    dated_games = [
        _date_key(game.get("game_date"))
        for game in season_games
        if _date_key(game.get("game_date")) is not None
    ]
    if not dated_games:
        raise ValueError(f"No dated enriched games for season {season}")

    start_date = min(dated_games)
    last_date = max(dated_games)
    end_date = f"{last_date}T23:59:59.999999Z"

    players = defaultdict(list)

    for record in iter_player_game_records(
        db_path=db_path,
        start_date=start_date,
        end_date=end_date,
    ):
        game_id = str(record["game_id"])

        if game_id not in season_game_ids:
            continue

        if not record["completed"]:
            continue

        if (
            cutoff_key is not None
            and _date_key(record.get("game_date")) > cutoff_key
        ):
            continue

        contextual_record = build_contextual_game_features(
            record,
            context_builder,
        )

        canonical_player_id = PLAYER_ID_CANONICAL.get(
            str(record["player_id"]), str(record["player_id"])
        )
        players[canonical_player_id].append({
            "record": record,
            "contextual_features": contextual_record,
        })

    results = []

    for player_id, entries in players.items():
        # Deduplicate overlapping games only when team and parsed stats agree.
        unique_entries = {}
        for entry in entries:
            record = entry["record"]
            game_id = str(record["game_id"])
            existing = unique_entries.get(game_id)

            if existing is None:
                unique_entries[game_id] = entry
                continue

            previous = existing["record"]
            previous_parsed = previous.get("parsed", {})
            current_parsed = record.get("parsed", {})

            if (
                previous_parsed.get("minutes") != current_parsed.get("minutes")
                or previous_parsed.get("stats") != current_parsed.get("stats")
                or previous_parsed.get("shooting") != current_parsed.get("shooting")
                or previous.get("team_name") != record.get("team_name")
                or str(previous.get("espn_team_id")) != str(record.get("espn_team_id"))
            ):
                raise ValueError(
                    f"Conflicting duplicate player records: "
                    f"player_id={player_id}, game_id={game_id}"
                )

            if str(record["player_id"]) == player_id:
                unique_entries[game_id] = entry

        entries = list(unique_entries.values())
        entries.sort(
            key=lambda entry: (
                entry["record"].get("game_date") or "",
                str(entry["record"]["game_id"]),
            )
        )

        records = [entry["record"] for entry in entries]

        raw_features = aggregate_player_features([
            {
                **record["parsed"],
                "game_id": record["game_id"],
                "game_date": record["game_date"],
            }
            for record in records
        ])

        # Attach opponent evidence to each game observation without changing
        # any raw metric values or the aggregate statistical calculations.
        for game_feature, entry in zip(
            raw_features["game_features"], entries
        ):
            contextual_game = entry["contextual_features"]
            record = entry["record"]
            game_feature["_team_key"] = str(
                record.get("espn_team_id") or record.get("team_name") or ""
            )
            difficulty = contextual_game.get("opponent_difficulty") or {}
            game_feature["opponent_difficulty"] = difficulty.get("scores", {})
            game_feature["opponent_difficulty_evidence"] = (
                difficulty.get("rating_ranks", {})
            )
            game_feature["opponent_context_available"] = bool(
                contextual_game.get("opponent_context")
            )
            game_feature["opponent_ratings_available"] = bool(
                contextual_game.get("context_available")
            )

        contextual_games = [
            entry["contextual_features"]
            for entry in entries
        ]

        opponent_context_found = sum(
            game["opponent_context"] is not None
            for game in contextual_games
        )

        rated_games = sum(
            game["context_available"]
            for game in contextual_games
        )

        opponent_context_missing = (
            len(contextual_games) - opponent_context_found
        )

        results.append({
            "player_id": player_id,
            "player_name": records[0]["player_name"],
            "position": records[0]["position"],
            "team_name": records[-1]["team_name"],
            "season": season,
            "first_game_date": records[0]["game_date"],
            "last_game_date": records[-1]["game_date"],
            "games_total": len(records),
            "raw_features": raw_features,
            "contextual_evidence": {
                "games": contextual_games,
                "games_with_opponent_context": opponent_context_found,
                "games_with_opponent_ratings": rated_games,
                "games_without_opponent_context": opponent_context_missing,
                "games_without_opponent_ratings": (
                    opponent_context_found - rated_games
                ),
                "opponent_context_coverage": (
                    opponent_context_found / len(records)
                ),
                "opponent_rating_coverage": (
                    rated_games / len(records)
                ),
            },
        })

    _attach_assist_percentage(results)

    results.sort(key=lambda player: player["player_id"])

    return {
        "season": season,
        "cutoff_date": cutoff_key,
        "data_start_date": start_date,
        "data_end_date": last_date,
        "completed_games_in_enrichment": len(season_game_ids),
        "players_evaluated": len(results),
        "players": results,
    }
