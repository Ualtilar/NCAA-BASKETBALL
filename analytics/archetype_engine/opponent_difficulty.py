"""Skill-specific opponent difficulty from pregame, same-season ratings.

Scores are ordinal evidence-strength indices, not probabilities and not
adjustments to observed player statistics. Rank differences are deliberately
compressed outside the top 50 to avoid false precision among weaker teams.
"""

from math import isfinite


# Rating key -> whether a lower value represents a tougher opponent.
SKILL_RATING_MAP = {
    "points": {"defensive_efficiency": True, "opponent_effective_field_goal_percentage": True},
    "points_per_40": {"defensive_efficiency": True, "opponent_effective_field_goal_percentage": True},
    "field_goals_made": {"defensive_efficiency": True, "opponent_effective_field_goal_percentage": True},
    "field_goals_attempted": {"defensive_efficiency": True, "opponent_effective_field_goal_percentage": True},
    "field_goal_percentage": {"defensive_efficiency": True, "opponent_effective_field_goal_percentage": True},
    "three_pointers_made": {"defensive_efficiency": True, "opponent_effective_field_goal_percentage": True},
    "three_pointers_attempted": {"defensive_efficiency": True, "opponent_effective_field_goal_percentage": True},
    "three_point_percentage": {"defensive_efficiency": True, "opponent_effective_field_goal_percentage": True},
    "effective_field_goal_percentage": {"defensive_efficiency": True, "opponent_effective_field_goal_percentage": True},
    "true_shooting_percentage": {"defensive_efficiency": True, "opponent_effective_field_goal_percentage": True},
    "assists": {
        "defensive_efficiency": True,
        "opponent_effective_field_goal_percentage": True,
    },
    "assists_per_40": {
        "defensive_efficiency": True,
        "opponent_effective_field_goal_percentage": True,
    },
    "assist_to_turnover_ratio": {
        "defensive_efficiency": True,
        "opponent_effective_field_goal_percentage": True,
    },
    "rebounds": {
        "defensive_rebound_percentage": False,
        "offensive_rebound_percentage": False,
    },
    "rebounds_per_40": {
        "defensive_rebound_percentage": False,
        "offensive_rebound_percentage": False,
    },
    "offensive_rebounds": {"defensive_rebound_percentage": False},
    "offensive_rebound_percentage": {"defensive_rebound_percentage": False},
    "defensive_rebounds": {"offensive_rebound_percentage": False},
    "defensive_rebound_percentage": {"offensive_rebound_percentage": False},
    # Blocks are challenged by strong offenses; steals by secure ball-handling.
    "blocks": {"offensive_efficiency": False, "effective_field_goal_percentage": False},
    "turnovers": {"defensive_turnover_rate": False},
    "steals": {"turnover_rate": True},
}


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    value = float(value)
    return value if isfinite(value) else None


def _rank_score(rank):
    """Soft-capped ordinal score: top 50 separated; lower ranks compressed."""
    if rank <= 50:
        return 1.0 - 0.20 * (rank - 1) / 49
    if rank <= 100:
        return 0.80 - 0.15 * (rank - 50) / 50
    if rank <= 200:
        return 0.65 - 0.15 * (rank - 100) / 100
    return 0.50 - 0.05 * min(rank - 200, 165) / 165


def rank_team_ratings(team_ratings):
    """Create per-rating ordinal ranks; missing ratings are excluded."""
    keys = {
        key
        for ratings in team_ratings.values()
        for key, value in ratings.items()
        if _number(value) is not None
    }
    ranked = {team_id: {} for team_id in team_ratings}
    for key in keys:
        values = [
            (team_id, _number(ratings.get(key)))
            for team_id, ratings in team_ratings.items()
            if _number(ratings.get(key)) is not None
        ]
        values.sort(key=lambda item: item[1])
        position = 0
        while position < len(values):
            end = position + 1
            while end < len(values) and values[end][1] == values[position][1]:
                end += 1
            # Average ranks preserve equal treatment for tied team ratings.
            average_rank = ((position + 1) + end) / 2.0
            for team_id, _ in values[position:end]:
                ranked[team_id][key] = average_rank
            position = end
    return ranked


def calculate_opponent_difficulty(opponent_ratings, league_ranks, opponent_team_id):
    """Return metric-specific challenge scores and transparent rank evidence."""
    if not opponent_ratings or opponent_ratings.get("games_played", 0) <= 0:
        return {"scores": {}, "rating_ranks": {}, "available": False}

    metric_ranks = league_ranks.get(str(opponent_team_id), {})
    scores = {}
    evidence = {}
    for metric_id, mapping in SKILL_RATING_MAP.items():
        component_scores = []
        components = {}
        for rating_key, lower_is_tougher in mapping.items():
            value = _number(opponent_ratings.get(rating_key))
            rank = metric_ranks.get(rating_key)
            if value is None or rank is None:
                continue
            # Lower defensive efficiency / opponent eFG is tougher.
            # Higher opponent ORB% / DRB% is tougher for the opposing rebounder.
            # For steals, low opponent turnover rate means better ball security.
            tough_rank = rank if lower_is_tougher else (
                _rank_for_descending(opponent_ratings, league_ranks, rating_key,
                                     opponent_team_id)
            )
            if tough_rank is None:
                continue
            teams_ranked = _rank_population(league_ranks, rating_key)
            league_population = len(league_ranks)
            league_coverage = (
                min(1.0, teams_ranked / league_population)
                if league_population else 0.0
            )

            # The observed rank is relative to teams with usable ratings.
            # Project that percentile onto the full 365-team D-I scale before
            # applying the rank curve. Otherwise, e.g. rank 10 of 10 early in
            # the season would incorrectly look like a top-10 national team.
            if teams_ranked > 1:
                rank_percentile = (tough_rank - 1.0) / (teams_ranked - 1.0)
                projected_rank = 1.0 + rank_percentile * 364.0
            else:
                # A single rated team cannot establish a league-relative rank.
                projected_rank = 183.0

            rank_difficulty = _rank_score(projected_rank)
            rating_games = opponent_ratings.get("games_played", 0)
            rating_reliability = (
                rating_games / (rating_games + 10.0)
                if rating_games > 0 else 0.0
            )
            # Both the opponent's own rating sample and league-wide rating
            # coverage limit how strongly an ordinal rank can affect evidence.
            difficulty = 0.5 + (
                rank_difficulty - 0.5
            ) * rating_reliability * league_coverage
            component_scores.append(difficulty)
            components[rating_key] = {
                "value": value,
                "rank": tough_rank,
                "projected_league_rank": projected_rank,
                "teams_ranked": teams_ranked,
                "league_population": league_population,
                "league_rating_coverage": league_coverage,
                "rank_difficulty": rank_difficulty,
                "rating_games": rating_games,
                "rating_sample_reliability": rating_reliability,
                "difficulty": difficulty,
            }
        if component_scores:
            scores[metric_id] = sum(component_scores) / len(component_scores)
            evidence[metric_id] = components

    return {
        "scores": scores,
        "rating_ranks": evidence,
        "available": bool(scores),
        "opponent_rating_games": opponent_ratings.get("games_played", 0),
        "opponent_rating_reliability": (
            opponent_ratings.get("games_played", 0)
            / (opponent_ratings.get("games_played", 0) + 10.0)
            if opponent_ratings.get("games_played", 0) > 0 else 0.0
        ),
    }


def _rank_population(league_ranks, rating_key):
    return sum(rating_key in ranks for ranks in league_ranks.values())


def _rank_for_descending(ratings, league_ranks, rating_key, team_id):
    """Convert ascending value rank to descending-strength rank."""
    rank = league_ranks.get(str(team_id), {}).get(rating_key)
    population = _rank_population(league_ranks, rating_key)
    if rank is None or population == 0:
        return None
    return population - rank + 1
