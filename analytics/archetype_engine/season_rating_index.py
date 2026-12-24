from bisect import bisect_left
from datetime import date, datetime
from collections import defaultdict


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


def _possessions(stats):
    values = (
        _number(stats.get("field_goals_attempted")),
        _number(stats.get("offensive_rebounds")),
        _number(stats.get("total_turnovers")),
        _number(stats.get("free_throws_attempted")),
    )

    if any(value is None for value in values):
        return None

    fga, oreb, turnovers, fta = values
    return fga - oreb + turnovers + 0.44 * fta


def _empty_totals():
    return {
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
        "games_played": 0,
    }


def _game_contribution(own, opponent):
    own_stats = own.get("statistics") or {}
    opponent_stats = opponent.get("statistics") or {}

    own_points = _number(own.get("points"))
    opponent_points = _number(opponent.get("points"))
    own_possessions = _possessions(own_stats)
    opponent_possessions = _possessions(opponent_stats)

    fgm = _number(own_stats.get("field_goals_made"))
    three_pm = _number(own_stats.get("three_pointers_made"))
    fga = _number(own_stats.get("field_goals_attempted"))
    oreb = _number(own_stats.get("offensive_rebounds"))

    opponent_fgm = _number(opponent_stats.get("field_goals_made"))
    opponent_three_pm = _number(
        opponent_stats.get("three_pointers_made")
    )
    opponent_fga = _number(
        opponent_stats.get("field_goals_attempted")
    )
    opponent_rebounds = _number(
        opponent_stats.get("total_rebounds")
    )
    opponent_oreb = _number(
        opponent_stats.get("offensive_rebounds")
    )
    turnovers = _number(own_stats.get("total_turnovers"))
    opponent_turnovers = _number(
        opponent_stats.get("total_turnovers")
    )

    values = (
        own_points, opponent_points,
        own_possessions, opponent_possessions,
        fgm, three_pm, fga, oreb,
        opponent_fgm, opponent_three_pm, opponent_fga,
        opponent_rebounds, opponent_oreb, turnovers,
        opponent_turnovers,
    )

    if any(value is None for value in values):
        return None

    if own_possessions <= 0 or opponent_possessions <= 0:
        return None

    own_rebounds = _number(own_stats.get("total_rebounds"))
    if own_rebounds is None:
        return None
    own_dreb = own_rebounds - oreb
    opponent_dreb = opponent_rebounds - opponent_oreb
    if own_dreb < 0 or opponent_dreb < 0:
        return None

    return {
        "points_for": own_points,
        "points_against": opponent_points,
        "possessions_for": own_possessions,
        "possessions_against": opponent_possessions,
        "field_goals_made": fgm,
        "three_pointers_made": three_pm,
        "field_goals_attempted": fga,
        "opponent_field_goals_made": opponent_fgm,
        "opponent_three_pointers_made": opponent_three_pm,
        "opponent_field_goals_attempted": opponent_fga,
        "offensive_rebounds": oreb,
        "opponent_offensive_rebounds": opponent_oreb,
        "opponent_defensive_rebounds": opponent_dreb,
        "defensive_rebounds": own_dreb,
        "turnovers": turnovers,
        "opponent_turnovers_forced": opponent_turnovers,
        "games_played": 1,
    }


def _add_totals(target, contribution):
    for key, value in contribution.items():
        target[key] += value


def _calculate_ratings(season, team_id, cutoff, totals):
    games_played = totals["games_played"]

    result = {
        "season": season,
        "team_id": str(team_id),
        "cutoff_date": cutoff.isoformat(),
        "games_played": games_played,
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
        return result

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

    rebound_opportunities = (
        totals["offensive_rebounds"]
        + totals["opponent_defensive_rebounds"]
    )
    defensive_rebound_opportunities = (
        totals["defensive_rebounds"]
        + totals["opponent_offensive_rebounds"]
    )

    result.update({
        "offensive_efficiency": (
            100 * divide(
                totals["points_for"],
                totals["possessions_for"],
            )
        ),
        "defensive_efficiency": (
            100 * divide(
                totals["points_against"],
                totals["possessions_against"],
            )
        ),
        "effective_field_goal_percentage": divide(
            efg_numerator,
            totals["field_goals_attempted"],
        ),
        "opponent_effective_field_goal_percentage": divide(
            opponent_efg_numerator,
            totals["opponent_field_goals_attempted"],
        ),
        "offensive_rebound_percentage": divide(
            totals["offensive_rebounds"],
            rebound_opportunities,
        ),
        "defensive_rebound_percentage": divide(
            totals["defensive_rebounds"],
            defensive_rebound_opportunities,
        ),
        "turnover_rate": divide(
            totals["turnovers"],
            totals["possessions_for"],
        ),
        "defensive_turnover_rate": divide(
            totals["opponent_turnovers_forced"],
            totals["possessions_against"],
        ),
        "point_differential_per_game": (
            totals["points_for"] - totals["points_against"]
        ) / games_played,
    })

    return result


class SeasonRatingIndex:
    """Daily cumulative opponent ratings for one season."""

    def __init__(self, games, season):
        self.season = season
        self._dates = defaultdict(list)
        self._snapshots = defaultdict(list)
        # Include every team in the season schedule, even before it has a
        # valid pregame rating, so rank coverage uses the full league universe.
        self._team_ids = set()

        totals = defaultdict(_empty_totals)

        season_games = []

        for game in games:
            if game.get("season") != season:
                continue
            if game.get("espn_status") != "STATUS_FINAL":
                continue

            game_date = _as_date(game.get("game_date"))
            teams = game.get("teams")

            if game_date is None:
                continue
            if not isinstance(teams, list) or len(teams) != 2:
                continue

            for team in teams:
                team_id = team.get("team_id")
                if team_id is not None and str(team_id).strip():
                    self._team_ids.add(str(team_id))

            season_games.append((game_date, game))

        season_games.sort(key=lambda item: item[0])

        index = 0

        while index < len(season_games):
            current_date = season_games[index][0]
            daily_games = []

            while (
                index < len(season_games)
                and season_games[index][0] == current_date
            ):
                daily_games.append(season_games[index][1])
                index += 1

            # Process the entire date as one batch.
            for game in daily_games:
                teams = game["teams"]

                first = teams[0]
                second = teams[1]

                first_id = str(first.get("team_id"))
                second_id = str(second.get("team_id"))

                if not first_id or not second_id:
                    continue
                if first_id == second_id:
                    continue

                first_contribution = _game_contribution(
                    first, second
                )
                second_contribution = _game_contribution(
                    second, first
                )

                if (
                    first_contribution is None
                    or second_contribution is None
                ):
                    continue

                _add_totals(
                    totals[first_id],
                    first_contribution,
                )
                _add_totals(
                    totals[second_id],
                    second_contribution,
                )

            # Store end-of-day totals. bisect_left ensures
            # lookups exclude the cutoff date itself.
            for team_id, team_totals in totals.items():
                self._dates[team_id].append(current_date)
                self._snapshots[team_id].append(
                    dict(team_totals)
                )

        # No post-season snapshot is needed. Every lookup is
        # strictly pregame and uses a calendar-date cutoff.

    def get_all_team_ratings(self, cutoff_date):
        """Return strictly pre-cutoff ratings for every team in this season."""
        cutoff = _as_date(cutoff_date)
        if cutoff is None:
            raise ValueError("cutoff_date is required")

        ratings = {}
        for team_id in sorted(self._team_ids | set(self._dates)):
            ratings[team_id] = self.get_team_ratings(team_id, cutoff)
        return ratings

    def get_team_ratings(self, team_id, cutoff_date):
        cutoff = _as_date(cutoff_date)

        if cutoff is None:
            raise ValueError("cutoff_date is required")

        team_id = str(team_id)
        dates = self._dates.get(team_id, [])

        position = bisect_left(dates, cutoff) - 1

        if position < 0:
            totals = _empty_totals()
        else:
            totals = self._snapshots[team_id][position]

        return _calculate_ratings(
            self.season,
            team_id,
            cutoff,
            totals,
        )

