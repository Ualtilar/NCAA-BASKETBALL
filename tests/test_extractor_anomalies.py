
from collectors.game_data import get_game_data, extract_players, extract_plays

GAMES = {
    "401365239": "Central Connecticut vs Quinnipiac",
    "401370125": "Detroit Mercy vs Louisville",
    "401372298": "UIC vs Loyola Chicago",
    "401376738": "Bradley vs Brown",
}

for game_id, name in GAMES.items():
    print("\n" + "=" * 65)
    print(name)
    print("=" * 65)

    data = get_game_data(game_id)

    players = extract_players(data, game_id)
    plays = extract_plays(data, game_id)

    missing_ids = [
        p for p in players
        if not p.get("player_id")
    ]

    missing_names = [
        p for p in players
        if not p.get("player")
    ]

    dnp_missing_ids = [
        p for p in missing_ids
        if p.get("did_not_play")
    ]

    played_missing_ids = [
        p for p in missing_ids
        if not p.get("did_not_play")
    ]

    print("Extracted player records:", len(players))
    print("Missing player IDs:", len(missing_ids))
    print("Missing player names:", len(missing_names))
    print("Missing-ID DNP records:", len(dnp_missing_ids))
    print("Missing-ID non-DNP records:", len(played_missing_ids))
    print("Extracted plays:", len(plays))

    for player in missing_ids:
        print(
            "MISSING ID:",
            player.get("player"),
            "| DNP:",
            player.get("did_not_play"),
            "| Stats:",
            player
        )
