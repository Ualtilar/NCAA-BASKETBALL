from collections import defaultdict


def safe_divide(numerator, denominator):
    if numerator is None or denominator is None or denominator == 0:
        return None
    return numerator / denominator


def calculate_game_features(parsed):
    """Calculate features from one parsed player-game record."""
    stats = parsed["stats"]
    shooting = parsed["shooting"]

    fgm = shooting["FG"]["made"]
    fga = shooting["FG"]["attempted"]
    three_pm = shooting["3PT"]["made"]
    three_pa = shooting["3PT"]["attempted"]
    ftm = shooting["FT"]["made"]
    fta = shooting["FT"]["attempted"]

    points = stats["PTS"]
    assists = stats["AST"]
    turnovers = stats["TO"]
    rebounds = stats["REB"]
    minutes = parsed["minutes"]

    efg_numerator = (
        fgm + 0.5 * three_pm
        if fgm is not None and three_pm is not None
        else None
    )

    ts_denominator = (
        2 * (fga + 0.44 * fta)
        if fga is not None and fta is not None
        else None
    )

    return {
        "points": points,
        "rebounds": rebounds,
        "assists": assists,
        "turnovers": turnovers,
        "steals": stats["STL"],
        "blocks": stats["BLK"],
        "offensive_rebounds": stats["OREB"],
        "defensive_rebounds": stats["DREB"],
        "personal_fouls": stats["PF"],
        "field_goals_made": fgm,
        "field_goals_attempted": fga,
        "three_pointers_made": three_pm,
        "three_pointers_attempted": three_pa,
        "free_throws_made": ftm,
        "free_throws_attempted": fta,
        "field_goal_percentage": safe_divide(fgm, fga),
        "three_point_percentage": safe_divide(three_pm, three_pa),
        "free_throw_percentage": safe_divide(ftm, fta),
        "effective_field_goal_percentage": safe_divide(
            efg_numerator, fga
        ),
        "true_shooting_percentage": safe_divide(
            points, ts_denominator
        ),
        "assist_to_turnover_ratio": safe_divide(
            assists, turnovers
        ),
        "points_per_40": safe_divide(
            points * 40 if points is not None else None, minutes
        ),
        "rebounds_per_40": safe_divide(
            rebounds * 40 if rebounds is not None else None, minutes
        ),
        "assists_per_40": safe_divide(
            assists * 40 if assists is not None else None, minutes
        ),
        "turnovers_per_40": safe_divide(
            turnovers * 40 if turnovers is not None else None, minutes
        ),
        "steals_per_40": safe_divide(
            stats["STL"] * 40 if stats["STL"] is not None else None, minutes
        ),
        "blocks_per_40": safe_divide(
            stats["BLK"] * 40 if stats["BLK"] is not None else None, minutes
        ),
        "defensive_rebounds_per_40": safe_divide(
            stats["DREB"] * 40 if stats["DREB"] is not None else None, minutes
        ),
        "minutes": minutes,
        "minutes_per_game": minutes,
        # Team-dependent assist percentage is attached after all teammates
        # have been aggregated in season_player_features.py.
        "assist_percentage": None,
        "data_quality": parsed["data_quality"],
        "game_id": parsed.get("game_id"),
        "game_date": parsed.get("game_date"),
    }


def _paired_totals(games, keys, require_positive_minutes=False):
    """Sum paired fields, optionally requiring real playing-time exposure."""
    valid_games = [
        game for game in games
        if all(game.get(key) is not None for key in keys)
        and (
            not require_positive_minutes
            or (
                isinstance(game.get("minutes"), (int, float))
                and not isinstance(game.get("minutes"), bool)
                and game["minutes"] > 0
            )
        )
    ]

    return {
        "totals": {
            key: sum(game[key] for game in valid_games)
            for key in keys
        },
        "games": len(valid_games),
    }


def aggregate_player_features(parsed_games):
    """Aggregate features while preserving missingness and sample consistency."""
    game_features = [
        calculate_game_features(game)
        for game in parsed_games
    ]

    eligible_games = [
        game for game in game_features
        if game["data_quality"] in (
            "COMPLETE_BOX_SCORE_WITH_MINUTES",
            "BOX_SCORE_WITHOUT_MINUTES",
        )
    ]

    games_with_minutes = sum(
        isinstance(game["minutes"], (int, float))
        and not isinstance(game["minutes"], bool)
        and game["minutes"] > 0
        for game in eligible_games
    )

    aggregate_keys = [
        "points", "rebounds", "assists", "turnovers",
        "steals", "blocks", "offensive_rebounds",
        "defensive_rebounds", "personal_fouls",
        "field_goals_made", "field_goals_attempted",
        "three_pointers_made", "three_pointers_attempted",
        "free_throws_made", "free_throws_attempted",
        "minutes",
    ]

    totals = {}
    counts = {}

    positive_minute_games = [
        game for game in eligible_games
        if isinstance(game.get("minutes"), (int, float))
        and not isinstance(game.get("minutes"), bool)
        and game["minutes"] > 0
    ]
    totals_with_minutes = {}
    for key in aggregate_keys:
        values = [
            game[key] for game in positive_minute_games
            if game.get(key) is not None
        ]
        totals_with_minutes[key] = sum(values) if values else None

    for key in aggregate_keys:
        values = [
            game[key] for game in eligible_games
            if game.get(key) is not None
            and (key != "minutes" or (
                isinstance(game.get(key), (int, float))
                and not isinstance(game.get(key), bool)
                and game[key] > 0
            ))
        ]
        counts[key] = len(values)
        totals[key] = sum(values) if values else None

    averages = {
        f"{key}_per_game": (
            totals[key] / counts[key] if counts[key] else None
        )
        for key in aggregate_keys
    }

    fg = _paired_totals(
        eligible_games,
        ["field_goals_made", "field_goals_attempted"],
    )
    three_pt = _paired_totals(
        eligible_games,
        ["three_pointers_made", "three_pointers_attempted"],
    )
    free_throw = _paired_totals(
        eligible_games,
        ["free_throws_made", "free_throws_attempted"],
    )
    efg = _paired_totals(
        eligible_games,
        [
            "field_goals_made",
            "three_pointers_made",
            "field_goals_attempted",
        ],
    )
    ts = _paired_totals(
        eligible_games,
        ["points", "field_goals_attempted", "free_throws_attempted"],
    )
    ast_to = _paired_totals(
        eligible_games,
        ["assists", "turnovers"],
    )

    points_per_40 = _paired_totals(
        eligible_games, ["points", "minutes"], require_positive_minutes=True
    )
    rebounds_per_40 = _paired_totals(
        eligible_games, ["rebounds", "minutes"], require_positive_minutes=True
    )
    assists_per_40 = _paired_totals(
        eligible_games, ["assists", "minutes"], require_positive_minutes=True
    )
    turnovers_per_40 = _paired_totals(
        eligible_games, ["turnovers", "minutes"], require_positive_minutes=True
    )
    steals_per_40 = _paired_totals(
        eligible_games, ["steals", "minutes"], require_positive_minutes=True
    )
    blocks_per_40 = _paired_totals(
        eligible_games, ["blocks", "minutes"], require_positive_minutes=True
    )
    defensive_rebounds_per_40 = _paired_totals(
        eligible_games, ["defensive_rebounds", "minutes"], require_positive_minutes=True
    )

    aggregate_metrics = {
        "points": averages["points_per_game"],
        "rebounds": averages["rebounds_per_game"],
        "assists": averages["assists_per_game"],
        "turnovers": averages["turnovers_per_game"],
        "steals": averages["steals_per_game"],
        "blocks": averages["blocks_per_game"],
        "offensive_rebounds": averages["offensive_rebounds_per_game"],
        "defensive_rebounds": averages["defensive_rebounds_per_game"],
        "personal_fouls": averages["personal_fouls_per_game"],
        "minutes_per_game": averages["minutes_per_game"],
        "assist_percentage": None,
        "three_pointers_made": averages["three_pointers_made_per_game"],
        "three_pointers_attempted": averages["three_pointers_attempted_per_game"],

        # Existing calculated metrics.
        "field_goal_percentage": safe_divide(
            fg["totals"].get("field_goals_made"),
            fg["totals"].get("field_goals_attempted"),
        ),
        "three_point_percentage": safe_divide(
            three_pt["totals"].get("three_pointers_made"),
            three_pt["totals"].get("three_pointers_attempted"),
        ),
        "free_throw_percentage": safe_divide(
            free_throw["totals"].get("free_throws_made"),
            free_throw["totals"].get("free_throws_attempted"),
        ),
        "effective_field_goal_percentage": safe_divide(
            efg["totals"].get("field_goals_made")
            + 0.5 * efg["totals"].get("three_pointers_made")
            if efg["games"] else None,
            efg["totals"].get("field_goals_attempted"),
        ),
        "true_shooting_percentage": safe_divide(
            ts["totals"].get("points"),
            (
                2 * (
                    ts["totals"].get("field_goals_attempted")
                    + 0.44 * ts["totals"].get("free_throws_attempted")
                )
            ) if ts["games"] else None,
        ),
        "assist_to_turnover_ratio": safe_divide(
            ast_to["totals"].get("assists"),
            ast_to["totals"].get("turnovers"),
        ),
        "points_per_40": safe_divide(
            points_per_40["totals"].get("points") * 40
            if points_per_40["games"] else None,
            points_per_40["totals"].get("minutes"),
        ),
        "rebounds_per_40": safe_divide(
            rebounds_per_40["totals"].get("rebounds") * 40
            if rebounds_per_40["games"] else None,
            rebounds_per_40["totals"].get("minutes"),
        ),
        "assists_per_40": safe_divide(
            assists_per_40["totals"].get("assists") * 40
            if assists_per_40["games"] else None,
            assists_per_40["totals"].get("minutes"),
        ),
        "turnovers_per_40": safe_divide(
            turnovers_per_40["totals"].get("turnovers") * 40
            if turnovers_per_40["games"] else None,
            turnovers_per_40["totals"].get("minutes"),
        ),
        "steals_per_40": safe_divide(
            steals_per_40["totals"].get("steals") * 40
            if steals_per_40["games"] else None,
            steals_per_40["totals"].get("minutes"),
        ),
        "blocks_per_40": safe_divide(
            blocks_per_40["totals"].get("blocks") * 40
            if blocks_per_40["games"] else None,
            blocks_per_40["totals"].get("minutes"),
        ),
        "defensive_rebounds_per_40": safe_divide(
            defensive_rebounds_per_40["totals"].get("defensive_rebounds") * 40
            if defensive_rebounds_per_40["games"] else None,
            defensive_rebounds_per_40["totals"].get("minutes"),
        ),
    }

    ratio_sample_counts = {
        "field_goal_percentage": fg["games"],
        "three_point_percentage": three_pt["games"],
        "free_throw_percentage": free_throw["games"],
        "effective_field_goal_percentage": efg["games"],
        "true_shooting_percentage": ts["games"],
        "assist_to_turnover_ratio": ast_to["games"],
        "points_per_40": points_per_40["games"],
        "rebounds_per_40": rebounds_per_40["games"],
        "assists_per_40": assists_per_40["games"],
        "turnovers_per_40": turnovers_per_40["games"],
        "steals_per_40": steals_per_40["games"],
        "blocks_per_40": blocks_per_40["games"],
        "defensive_rebounds_per_40": defensive_rebounds_per_40["games"],
        "assist_percentage": 0,
    }

    quality_counts = defaultdict(int)
    for game in parsed_games:
        quality_counts[game["data_quality"]] += 1

    zero_minute_records = [
        game for game in game_features
        if game.get("data_quality") != "EXPLICIT_DNP"
        and isinstance(game.get("minutes"), (int, float))
        and not isinstance(game.get("minutes"), bool)
        and game["minutes"] == 0
    ]
    nonzero_stat_fields = (
        "points", "rebounds", "assists", "turnovers", "steals", "blocks",
        "offensive_rebounds", "defensive_rebounds", "personal_fouls",
        "field_goals_made", "field_goals_attempted", "three_pointers_made",
        "three_pointers_attempted", "free_throws_made", "free_throws_attempted",
    )
    zero_minute_records_with_stats = sum(
        any(
            isinstance(game.get(key), (int, float))
            and not isinstance(game.get(key), bool)
            and game[key] != 0
            for key in nonzero_stat_fields
        )
        for game in zero_minute_records
    )

    return {
        "games_total": len(parsed_games),
        "games_with_performance_data": len(eligible_games),
        "games_with_minutes": games_with_minutes,
        "games_excluded": len(parsed_games) - len(eligible_games),
        "totals": totals,
        "totals_with_minutes": totals_with_minutes,
        "averages": averages,
        "metrics": aggregate_metrics,
        "quality_counts": dict(quality_counts),
        "anomaly_counts": {
            "zero_minute_non_dnp_records": len(zero_minute_records),
            "zero_minute_records_with_nonzero_stats": zero_minute_records_with_stats,
        },
        "metric_coverage": {
            **{
                key: counts[key] / len(eligible_games)
                if eligible_games else 0.0
                for key in aggregate_keys
            },
            "minutes_per_game": (
                counts["minutes"] / len(eligible_games)
                if eligible_games else 0.0
            ),
        },
        "metric_sample_counts": {
            **counts,
            "minutes_per_game": counts["minutes"],
        },
        "ratio_sample_counts": ratio_sample_counts,
        "game_features": game_features,
    }



