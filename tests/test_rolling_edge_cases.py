
from analytics.statistics import (
    get_player_game_log,
    get_rolling_trends
)

# Find players with different numbers of eligible games.
# These IDs come from the existing database.
import sqlite3
from analytics.statistics import DB_PATH, D1_TEAM_IDS

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

placeholders = ",".join("?" for _ in D1_TEAM_IDS)

rows = conn.execute(f"""
    SELECT DISTINCT pgs.player_id
    FROM player_game_stats pgs
    WHERE CAST(pgs.espn_team_id AS TEXT)
        IN ({placeholders})
""", tuple(sorted(D1_TEAM_IDS))).fetchall()

conn.close()

groups = {}

for row in rows:
    player_id = row["player_id"]
    games = get_player_game_log(player_id)

    played = [
        g for g in games
        if not g["did_not_play"] and g["minutes"] > 0
    ]

    count = len(played)

    if count not in groups:
        groups[count] = player_id

print("\nROLLING EDGE CASE VERIFICATION")
print("=" * 60)

# Case 1: Fewer than five played games
short_id = next(
    (pid for count, pid in groups.items() if 1 <= count < 5),
    None
)

assert short_id is not None, "No player with 1-4 played games found."

short_result = get_rolling_trends(short_id)

assert short_result["games_in_window"] < 5
assert short_result["sample_complete"] is False

print("Fewer than five games: PASS")

# Case 2: Exactly five played games
five_id = groups.get(5)

if five_id is not None:
    five_result = get_rolling_trends(five_id)

    assert five_result["games_in_window"] == 5
    assert five_result["sample_complete"] is True

    print("Exactly five games: PASS")
else:
    print("Exactly five games: NOT AVAILABLE IN DATABASE")

# Case 3: Zero eligible games
zero_id = groups.get(0)

if zero_id is not None:
    zero_result = get_rolling_trends(zero_id)

    assert zero_result is None

    print("Zero eligible games: PASS")
else:
    print("Zero eligible games: NOT AVAILABLE IN DATABASE")

# Case 4: Default window
default_result = get_rolling_trends(short_id)
explicit_result = get_rolling_trends(short_id, window=5)

assert default_result == explicit_result

print("Default five-game window: PASS")

print("\nEDGE CASE VERIFICATION COMPLETED")
