import json
from pathlib import Path


DEFAULT_ENRICHMENT_PATH = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "backtest"
    / "games_enriched.jsonl"
)


def iter_enriched_games(path=None):
    """Stream enriched game records from a JSONL file."""
    source_path = Path(path or DEFAULT_ENRICHMENT_PATH)

    if not source_path.exists():
        raise FileNotFoundError(
            f"Enrichment file not found: {source_path}"
        )

    with source_path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
                game = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Invalid JSON on line {line_number}"
                ) from exc

            if not isinstance(game, dict):
                raise ValueError(
                    f"Expected game object on line {line_number}"
                )

            yield game


def get_opponent_context(player_record, enriched_game):
    """
    Match a player-game record to its team and opponent.

    Returns None if the game or team cannot be matched.
    """
    if str(player_record.get("game_id")) != str(
        enriched_game.get("game_id")
    ):
        return None

    player_team_id = player_record.get("espn_team_id")

    if player_team_id is None:
        return None

    player_team_id = str(player_team_id)

    teams = enriched_game.get("teams")

    if not isinstance(teams, list) or len(teams) != 2:
        return None

    matching_teams = [
        team for team in teams
        if str(team.get("team_id")) == player_team_id
    ]

    if len(matching_teams) != 1:
        return None

    own_team = matching_teams[0]
    opponent = next(
        team for team in teams
        if team is not own_team
    )

    return {
        "game_id": str(enriched_game["game_id"]),
        "game_date": enriched_game.get("game_date"),
        "season": enriched_game.get("season"),
        "espn_status": enriched_game.get("espn_status"),
        "neutral_site": enriched_game.get("neutral_site"),
        "team_id": str(own_team["team_id"]),
        "team_name": own_team.get("team_name"),
        "home_away": own_team.get("home_away"),
        "team_points": own_team.get("points"),
        "team_statistics": dict(
            own_team.get("statistics") or {}
        ),
        "opponent_team_id": str(opponent["team_id"]),
        "opponent_team_name": opponent.get("team_name"),
        "opponent_home_away": opponent.get("home_away"),
        "opponent_points": opponent.get("points"),
        "opponent_statistics": dict(
            opponent.get("statistics") or {}
        ),
    }
