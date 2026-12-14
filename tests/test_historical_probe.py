
from collectors.game_data import (
    get_games,
    get_game_data,
    extract_players,
    extract_plays
)

TEST_DATE = "20211109"

print("=" * 65)
print("HISTORICAL DATA RETRIEVAL TEST")
print("Date:", TEST_DATE)
print("=" * 65)

# 1. Retrieve historical scoreboard
games = get_games(TEST_DATE)

print("\n1. SCOREBOARD")
print("Games returned:", len(games))

for game in games[:10]:
    status = (
        game.get("status", {})
        .get("type", {})
        .get("state", "unknown")
    )

    print(
        game.get("id"),
        "|",
        game.get("name"),
        "|",
        status
    )

# 2. Find a completed game
completed = [
    game for game in games
    if (
        game.get("status", {})
        .get("type", {})
        .get("state")
        == "post"
    )
]

if not completed:
    print("\nNO COMPLETED GAMES FOUND ON TEST DATE.")
    raise SystemExit

game = completed[0]
game_id = str(game["id"])

print("\n2. GAME SUMMARY")
print("Selected game:", game.get("name"))
print("Game ID:", game_id)

data = get_game_data(game_id)

print("Summary retrieved:", bool(data))
print("Summary keys:", list(data.keys()))

# 3. Extract player records
players = extract_players(data, game_id)

print("\n3. PLAYER EXTRACTION")
print("Player records:", len(players))

player_ids = [
    str(player["player_id"])
    for player in players
    if player.get("player_id")
]

print("Unique player IDs:", len(set(player_ids)))
print("Duplicate player IDs:", len(player_ids) - len(set(player_ids)))

print(
    "DNP records:",
    sum(1 for p in players if p.get("did_not_play"))
)

print(
    "Records missing player IDs:",
    sum(1 for p in players if not p.get("player_id"))
)

print("\nPLAYER SAMPLE")

for player in players[:5]:
    print(
        player.get("player"),
        "| Team:", player.get("team"),
        "| ID:", player.get("player_id"),
        "| DNP:", player.get("did_not_play"),
        "| MIN:", player.get("MIN")
    )

# 4. Extract play-by-play
plays = extract_plays(data, game_id)

print("\n4. PLAY-BY-PLAY")
print("Play records:", len(plays))

print("\n" + "=" * 65)
print("HISTORICAL PROBE COMPLETED")
print("=" * 65)
