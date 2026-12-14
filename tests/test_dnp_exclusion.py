
import sqlite3

from analytics.statistics import (
    DB_PATH,
    D1_TEAM_IDS,
    get_player_game_log,
    get_rolling_trends
)

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

placeholders = ",".join("?" for _ in D1_TEAM_IDS)

players = conn.execute(f"""
    SELECT
        p.player_id,
        p.player_name
    FROM players p
    JOIN player_game_stats pgs
        ON CAST(p.player_id AS TEXT) =
           CAST(pgs.player_id AS TEXT)
    WHERE CAST(pgs.espn_team_id AS TEXT)
        IN ({placeholders})
    GROUP BY p.player_id, p.player_name
""", tuple(sorted(D1_TEAM_IDS))).fetchall()

conn.close()

stats = [
    "points", "rebounds", "assists",
    "turnovers", "steals", "blocks"
]

tested = 0

print("\nDNP EXCLUSION VERIFICATION")
print("=" * 60)

for player in players:

    games = get_player_game_log(player["player_id"])

    dnp_games = [
        g for g in games
        if g["did_not_play"]
    ]

    played_games = [
        g for g in games
        if not g["did_not_play"] and g["minutes"] > 0
    ]

    if not dnp_games or not played_games:
        continue

    recent = played_games[-5:]

    result = get_rolling_trends(
        player["player_id"], window=5
    )

    assert result is not None

    assert result["games_in_window"] == len(recent)

    assert result["sample_complete"] == (
        len(recent) == 5
    )

    for stat in stats:

        expected = sum(
            game[stat] for game in recent
        ) / len(recent)

        actual = result[f"{stat}_avg"]

        assert abs(expected - actual) < 1e-10, (
            f"{player['player_name']} | {stat} "
            f"| Expected: {expected} "
            f"| Actual: {actual}"
        )

    print(
        f"{player['player_name']} | "
        f"DNP records: {len(dnp_games)} | "
        f"Played games in window: {len(recent)} | PASS"
    )

    tested += 1

    if tested == 10:
        break

assert tested > 0, "No eligible players with DNP records found."

print("\nDNP EXCLUSION VERIFICATION COMPLETED")
print(f"Players tested: {tested}")
