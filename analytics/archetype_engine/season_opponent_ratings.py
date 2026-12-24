from datetime import date, datetime


def _as_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if not value:
        return None
    return date.fromisoformat(str(value)[:10])


def _number(value):
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _team_possessions(stats):
    fga = _number(stats.get("field_goals_attempted"))
    oreb = _number(stats.get("offensive_rebounds"))
    turnovers = _number(stats.get("total_turnovers"))
    fta = _number(stats.get("free_throws_attempted"))

    if any(v is None for v in (fga, oreb, turnovers, fta)):
        return None

    return fga - oreb + turnovers + 0.44 * fta


def get_pregame_team_ratings(games, season, team_id, cutoff_date):
    """Calculate a team's season-to-date ratings before a game date."""
    cutoff = _as_date(cutoff_date)

    if cutoff is None:
        raise ValueError("cutoff_date is required")

    team_id = str(team_id)

    totals = {
        "points_for": 0.0,
        "points_against": 0.0,
        "possessions_for": 0.0,
        "possessions_against": 0.0,
        "field_goals_made": 0.0,
        "three_pointers_made": 0.0,
        "field_goals_attempted": 0.0,
        "opponent_field_goals_made": 0.0,
        "opponent_three_pointers_made": 0.0,
        "opponent_field_goals_attempted": 0.0,
        "offensive_rebounds": 0.0,
        "opponent_offensive_rebounds": 0.0,
        "opponent_defensive_rebounds": 0.0,
        "defensive_rebounds": 0.0,
        "turnovers": 0.0,
        "opponent_turnovers_forced": 0.0,
    }

    games_played = 0

    for game in games:
        if game.get("season") != season:
            continue
        if game.get("espn_status") != "STATUS_FINAL":
            continue

        game_date = _as_date(game.get("game_date"))
        if game_date is None or game_date >= cutoff:
            continue

        teams = game.get("teams")
        if not isinstance(teams, list) or len(teams) != 2:
            continue

        matching = [
            team for team in teams
            if str(team.get("team_id")) == team_id
        ]
        if len(matching) != 1:
            continue

        own = matching[0]
        opponent = next(team for team in teams if team is not own)

        own_stats = own.get("statistics") or {}
        opponent_stats = opponent.get("statistics") or {}

        own_points = _number(own.get("points"))
        opponent_points = _number(opponent.get("points"))
        own_possessions = _team_possessions(own_stats)
        opponent_possessions = _team_possessions(opponent_stats)

        if (
            own_points is None
            or opponent_points is None
            or own_possessions is None
            or opponent_possessions is None
            or own_possessions <= 0
            or opponent_possessions <= 0
        ):
            continue

        fgm = _number(own_stats.get("field_goals_made"))
        three_pm = _number(own_stats.get("three_pointers_made"))
        fga = _number(own_stats.get("field_goals_attempted"))
        oreb = _number(own_stats.get("offensive_rebounds"))
        own_total_rebounds = _number(own_stats.get("total_rebounds"))

        opponent_fgm = _number(opponent_stats.get("field_goals_made"))
        opponent_three_pm = _number(
            opponent_stats.get("three_pointers_made")
        )
        opponent_fga = _number(
            opponent_stats.get("field_goals_attempted")
        )
        opponent_total_rebounds = _number(
            opponent_stats.get("total_rebounds")
        )
        opponent_oreb = _number(
            opponent_stats.get("offensive_rebounds")
        )
        turnovers = _number(own_stats.get("total_turnovers"))
        opponent_turnovers = _number(
            opponent_stats.get("total_turnovers")
        )

        if any(v is None for v in (
            fgm, three_pm, fga, oreb, own_total_rebounds,
            opponent_fgm, opponent_three_pm, opponent_fga,
            opponent_total_rebounds, opponent_oreb, turnovers,
            opponent_turnovers,
        )):
            continue

        own_dreb = own_total_rebounds - oreb
        opponent_dreb = opponent_total_rebounds - opponent_oreb
        if own_dreb < 0 or opponent_dreb < 0:
            continue

        totals["points_for"] += own_points
        totals["points_against"] += opponent_points
        totals["possessions_for"] += own_possessions
        totals["possessions_against"] += opponent_possessions
        totals["field_goals_made"] += fgm
        totals["three_pointers_made"] += three_pm
        totals["field_goals_attempted"] += fga
        totals["opponent_field_goals_made"] += opponent_fgm
        totals["opponent_three_pointers_made"] += opponent_three_pm
        totals["opponent_field_goals_attempted"] += opponent_fga
        totals["offensive_rebounds"] += oreb
        totals["opponent_offensive_rebounds"] += opponent_oreb
        totals["opponent_defensive_rebounds"] += opponent_dreb
        totals["defensive_rebounds"] += own_dreb
        totals["turnovers"] += turnovers
        totals["opponent_turnovers_forced"] += opponent_turnovers

        games_played += 1

    empty_ratings = {
        "offensive_efficiency": None,
        "defensive_efficiency": None,
        "effective_field_goal_percentage": None,
        "opponent_effective_field_goal_percentage": None,
        "offensive_rebound_percentage": None,
        "defensive_rebound_percentage": None,
        "turnover_rate": None,
        "defensive_turnover_rate": None,
        "point_differential_per_game": None,
    }

    if games_played == 0:
        return {
            "season": season,
            "team_id": team_id,
            "cutoff_date": cutoff.isoformat(),
            "games_played": 0,
            **empty_ratings,
        }

    def divide(numerator, denominator):
        if denominator is None or denominator <= 0:
            return None
        return numerator / denominator

    efg_numerator = (
        totals["field_goals_made"]
        + 0.5 * totals["three_pointers_made"]
    )
    opponent_efg_numerator = (
        totals["opponent_field_goals_made"]
        + 0.5 * totals["opponent_three_pointers_made"]
    )

    offensive_rebound_opportunities = (
        totals["offensive_rebounds"]
        + totals["opponent_defensive_rebounds"]
    )
    defensive_rebound_opportunities = (
        totals["defensive_rebounds"]
        + totals["opponent_offensive_rebounds"]
    )

    return {
        "season": season,
        "team_id": team_id,
        "cutoff_date": cutoff.isoformat(),
        "games_played": games_played,
        "offensive_efficiency": (
            100 * divide(
                totals["points_for"], totals["possessions_for"]
            )
        ),
        "defensive_efficiency": (
            100 * divide(
                totals["points_against"], totals["possessions_against"]
            )
        ),
        "effective_field_goal_percentage": divide(
            efg_numerator, totals["field_goals_attempted"]
        ),
        "opponent_effective_field_goal_percentage": divide(
            opponent_efg_numerator,
            totals["opponent_field_goals_attempted"],
        ),
        "offensive_rebound_percentage": divide(
            totals["offensive_rebounds"],
            offensive_rebound_opportunities,
        ),
        "defensive_rebound_percentage": divide(
            totals["defensive_rebounds"],
            defensive_rebound_opportunities,
        ),
        "turnover_rate": divide(
            totals["turnovers"], totals["possessions_for"]
        ),
        "defensive_turnover_rate": divide(
            totals["opponent_turnovers_forced"],
            totals["possessions_against"],
        ),
        "point_differential_per_game": (
            totals["points_for"] - totals["points_against"]
        ) / games_played,
    }
