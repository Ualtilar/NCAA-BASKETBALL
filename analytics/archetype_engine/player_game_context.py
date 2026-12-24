from analytics.archetype_engine.opponent_context import (
    get_opponent_context,
)
from analytics.archetype_engine.season_rating_index import (
    SeasonRatingIndex,
)
from analytics.archetype_engine.opponent_difficulty import (
    rank_team_ratings,
    calculate_opponent_difficulty,
)


class PlayerGameContextBuilder:
    """Reusable, indexed player-game context lookup."""

    def __init__(self, season_games, season):
        self.season = season
        self.games_by_id = {}

        for game in season_games:
            if game.get("season") != season:
                continue

            game_id = str(game["game_id"])

            if game_id in self.games_by_id:
                raise ValueError(f"Duplicate game ID: {game_id}")

            self.games_by_id[game_id] = game

        self.rating_index = SeasonRatingIndex(
            season_games,
            season,
        )
        self._league_ranks_by_date = {}

    def build(self, player_record):
        game_id = str(player_record.get("game_id"))
        current_game = self.games_by_id.get(game_id)

        if current_game is None:
            return None

        game_date = current_game.get("game_date")

        if not game_date:
            return None

        context = get_opponent_context(
            player_record,
            current_game,
        )

        if context is None:
            return None

        opponent_ratings = self.rating_index.get_team_ratings(
            context["opponent_team_id"],
            game_date,
        )
        date_key = str(game_date)[:10]
        if date_key not in self._league_ranks_by_date:
            league_ratings = self.rating_index.get_all_team_ratings(game_date)
            self._league_ranks_by_date[date_key] = rank_team_ratings(
                league_ratings
            )
        opponent_difficulty = calculate_opponent_difficulty(
            opponent_ratings,
            self._league_ranks_by_date[date_key],
            context["opponent_team_id"],
        )

        return {
            "player_id": player_record.get("player_id"),
            "game_id": game_id,
            "game_date": game_date,
            "season": self.season,
            "team_id": context["team_id"],
            "team_name": context["team_name"],
            "opponent_team_id": context["opponent_team_id"],
            "opponent_team_name": context["opponent_team_name"],
            "opponent_ratings": opponent_ratings,
            "opponent_difficulty": opponent_difficulty,
            "opponent_rating_games": opponent_ratings["games_played"],
            "opponent_ratings_available": (
                opponent_ratings["games_played"] > 0
            ),
        }


def build_player_game_context(
    player_record,
    season_games=None,
    rating_index=None,
):
    """Backward-compatible single-record context builder."""
    game_id = str(player_record.get("game_id"))

    if season_games is None:
        raise ValueError("season_games is required")

    current_game = next(
        (
            game for game in season_games
            if str(game.get("game_id")) == game_id
        ),
        None,
    )

    if current_game is None:
        return None

    season = current_game.get("season")
    game_date = current_game.get("game_date")

    if not season or not game_date:
        return None

    context = get_opponent_context(
        player_record,
        current_game,
    )

    if context is None:
        return None

    if rating_index is None:
        rating_index = SeasonRatingIndex(season_games, season)

    if rating_index.season != season:
        raise ValueError("Rating index season does not match game season")

    opponent_ratings = rating_index.get_team_ratings(
        context["opponent_team_id"],
        game_date,
    )
    league_ranks = rank_team_ratings(
        rating_index.get_all_team_ratings(game_date)
    )
    opponent_difficulty = calculate_opponent_difficulty(
        opponent_ratings, league_ranks, context["opponent_team_id"]
    )

    return {
        "player_id": player_record.get("player_id"),
        "game_id": game_id,
        "game_date": game_date,
        "season": season,
        "team_id": context["team_id"],
        "team_name": context["team_name"],
        "opponent_team_id": context["opponent_team_id"],
        "opponent_team_name": context["opponent_team_name"],
        "opponent_ratings": opponent_ratings,
        "opponent_difficulty": opponent_difficulty,
        "opponent_rating_games": opponent_ratings["games_played"],
        "opponent_ratings_available": (
            opponent_ratings["games_played"] > 0
        ),
    }
