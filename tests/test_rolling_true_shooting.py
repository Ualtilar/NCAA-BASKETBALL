
from analytics.statistics import (
    get_player_game_log,
    get_rolling_trends,
    DB_PATH,
    D1_TEAM_IDS
)

import sqlite3

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

placeholders = ",".join("?" for _ in D1_TEAM_IDS)

players = conn.execute(f"""
    SELECT
        p.player_id,
        p.player_name,
        COUNT(pgs.id) AS records
    FROM players p
    JOIN player_game_stats pgs
        ON CAST(p.player_id AS TEXT) =
           CAST(pgs.player_id AS TEXT)
    WHERE CAST(pgs.espn_team_id AS TEXT)
        IN ({placeholders})
    GROUP BY p.player_id, p.player_name
    HAVING COUNT(pgs.id) >= 4
    LIMIT 10
""", tuple(sorted(D1_TEAM_IDS))).fetchall()

conn.close()

print("\nFOUR-GAME ROLLING VERIFICATION")
print("=" * 65)

assert len(players) > 0, "No eligible players found."

for player in players:

    player_id = player["player_id"]

    games = get_player_game_log(player_id)

    played = [
        g for g in games
        if not g["did_not_play"] and g["minutes"] > 0
    ]

    recent = played[-4:]

    if not recent:
        continue

    points = sum(g["points"] for g in recent)
    fga = sum(g["fga"] for g in recent)
    fta = sum(g["fta"] for g in recent)

    denominator = 2 * (fga + 0.44 * fta)

    expected_ts = (
        points / denominator
        if denominator > 0 else None
    )

    actual = get_rolling_trends(player_id, window=4)

    assert actual["games_in_window"] == len(recent)

    assert actual["sample_complete"] == (
        len(recent) == 4
    )

    if expected_ts is not None:
        assert abs(
            actual["average_ts_pct"] - expected_ts
        ) < 1e-10

    print(f"\n{player['player_name']}")
    print("Games:", actual["games_in_window"])
    print("Complete:", actual["sample_complete"])
    print("Independent TS%:", expected_ts)
    print("Function TS%:", actual["average_ts_pct"])
    print("RESULT: PASS")

print("\nALL TESTS COMPLETED")
