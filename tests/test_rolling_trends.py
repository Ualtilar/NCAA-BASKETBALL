
from analytics.statistics import (
    get_player_game_log,
    get_rolling_trends,
    DB_PATH
)

import sqlite3

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

players = conn.execute("""
    SELECT
        p.player_id,
        p.player_name,
        COUNT(pgs.id) AS records
    FROM players p
    JOIN player_game_stats pgs
        ON CAST(p.player_id AS TEXT) = CAST(pgs.player_id AS TEXT)
    GROUP BY p.player_id, p.player_name
    HAVING COUNT(pgs.id) >= 5
    LIMIT 10
""").fetchall()

conn.close()

print("\nROLLING TS% VERIFICATION")
print("=" * 65)
print("Players selected:", len(players))

for player in players:

    player_id = player["player_id"]

    games = get_player_game_log(player_id)

    played = [
        g for g in games
        if not g["did_not_play"] and g["minutes"] > 0
    ]

    recent = played[-5:]

    print(f"\nPLAYER: {player['player_name']}")
    print("D1 games available:", len(played))

    if not recent:
        print("SKIPPED: No eligible D1 games")
        continue

    points = sum(g["points"] for g in recent)
    fga = sum(g["fga"] for g in recent)
    fta = sum(g["fta"] for g in recent)

    denominator = 2 * (fga + 0.44 * fta)

    expected_ts = (
        points / denominator
        if denominator > 0 else None
    )

    actual = get_rolling_trends(player_id)

    print("Games in window:", actual["games_in_window"])
    print("Sample complete:", actual["sample_complete"])
    print("Independent TS%:", expected_ts)
    print("Function TS%:", actual["average_ts_pct"])

    assert actual["games_in_window"] == len(recent)

    assert actual["sample_complete"] == (len(recent) == 5)

    if expected_ts is not None:
        assert abs(
            expected_ts - actual["average_ts_pct"]
        ) < 1e-10

    print("RESULT: PASS")

print("\nVERIFICATION FINISHED")
