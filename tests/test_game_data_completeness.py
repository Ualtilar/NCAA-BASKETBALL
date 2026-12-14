
from collectors.game_data import get_game_data, extract_players, extract_plays

GAME_IDS = [
    "401365239",   # Normal box score + unidentified DNPs
    "401575451",   # Normal box score + PBP
    "401371246",   # Historical game with PBP
]
for game_id in GAME_IDS:
    print("\n" + "=" * 65)
    print("GAME:", game_id)
    print("=" * 65)

    data = get_game_data(game_id)

    boxscore = data.get("boxscore")
    plays_key_exists = "plays" in data

    boxscore_players = (
        boxscore.get("players")
        if isinstance(boxscore, dict)
        else None
    )

    players = extract_players(data, game_id)
    plays = extract_plays(data, game_id)

    print("Boxscore key exists:", "boxscore" in data)
    print("Boxscore is dictionary:", isinstance(boxscore, dict))
    print("Boxscore players key exists:",
          isinstance(boxscore, dict) and "players" in boxscore)

    print("Team sections:", len(boxscore_players or []))
    print("Extracted player records:", len(players))
    print("Identified player records:",
          sum(1 for p in players if p.get("player_id")))
    print("Unidentified player records:",
          sum(1 for p in players if not p.get("player_id")))

    print("Plays key exists:", plays_key_exists)
    print("Plays value type:", type(data.get("plays")).__name__)
    print("Raw plays count:", len(data.get("plays") or []))
    print("Extracted plays:", len(plays))
