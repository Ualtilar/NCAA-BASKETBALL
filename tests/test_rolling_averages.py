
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
    HAVING COUNT(pgs.id) >= 2
    LIMIT 10
""", tuple(sorted(D1_TEAM_IDS))).fetchall()

conn.close()

stats = [
    "points", "rebounds", "assists",
    "turnovers", "steals", "blocks"
]

print("\nCOUNTING STAT VERIFICATION")
print("=" * 60)

for player in players:

    games = get_player_game_log(player["player_id"])

    played = [
        g for g in games
        if not g["did_not_play"] and g["minutes"] > 0
    ]

    recent = played[-5:]

    if not recent:
        continue

    result = get_rolling_trends(
        player["player_id"], window=5
    )

    for stat in stats:

        expected = sum(
            game[stat] for game in recent
        ) / len(recent)

        actual = result[f"{stat}_avg"]

        assert abs(expected - actual) < 1e-10, (
            f"{player['player_name']} | "
            f"{stat} | Expected {expected} "
            f"| Actual {actual}"
        )

    print(
        f"{player['player_name']} | "
        f"Games: {result['games_in_window']} | PASS"
    )

print("\nCOUNTING STAT VERIFICATION COMPLETED")
