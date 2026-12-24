from analytics.archetype_engine.opponent_context import (
    DEFAULT_ENRICHMENT_PATH,
    iter_enriched_games,
)


def load_season_games(season, path=None):
    """
    Load completed games from exactly one requested season.

    Results are sorted chronologically. Duplicate game IDs are
    rejected to prevent accidental double-counting.
    """
    if not season:
        raise ValueError("A season must be specified")

    games = []
    seen_game_ids = set()

    for game in iter_enriched_games(
        path or DEFAULT_ENRICHMENT_PATH
    ):
        if game.get("season") != season:
            continue

        if game.get("espn_status") != "STATUS_FINAL":
            continue

        game_id = str(game.get("game_id"))

        if not game_id or game_id == "None":
            raise ValueError("Enriched game is missing game_id")

        if game_id in seen_game_ids:
            raise ValueError(
                f"Duplicate game ID in season {season}: {game_id}"
            )

        seen_game_ids.add(game_id)
        games.append(game)

    games.sort(
        key=lambda game: (
            game.get("game_date") or "",
            str(game["game_id"]),
        )
    )

    return games
