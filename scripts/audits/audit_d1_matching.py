import sqlite3
from pathlib import Path

from analytics.statistics import D1_TEAM_IDS

DB_PATH = Path(__file__).resolve().parent / "data" / "scouting.db"

conn = sqlite3.connect(DB_PATH)

print("\nD1 TEAM MATCHING AUDIT")
print("=" * 55)

print("D1 team IDs loaded:", len(D1_TEAM_IDS))

total = conn.execute("""
    SELECT COUNT(*)
    FROM player_game_stats
""").fetchone()[0]

matched = conn.execute("""
    SELECT COUNT(*)
    FROM player_game_stats
    WHERE CAST(espn_team_id AS TEXT) IN ({})
""".format(",".join("?" for _ in D1_TEAM_IDS)),
tuple(sorted(D1_TEAM_IDS))).fetchone()[0]

print("Total player-game records:", total)
print("Records matching D1 teams:", matched)

print("\nSample stored team IDs:")
for row in conn.execute("""
    SELECT DISTINCT espn_team_id
    FROM player_game_stats
    LIMIT 15
"""):
    print(row[0])

conn.close()
