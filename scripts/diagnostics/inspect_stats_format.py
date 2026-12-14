
import sqlite3
import json
from pathlib import Path

conn = sqlite3.connect(
    Path("data") / "scouting.db"
)

rows = conn.execute("""
    SELECT
        player_id,
        team_name,
        espn_team_id,
        stats_json
    FROM player_game_stats
    WHERE espn_team_id = '41'
    LIMIT 3
""").fetchall()

for row in rows:
    print("\n" + "=" * 60)
    print("PLAYER ID:", row[0])
    print("TEAM:", row[1])
    print("ESPN TEAM ID:", row[2])

    stats = json.loads(row[3])

    print("\nAVAILABLE STAT KEYS:")
    print(list(stats.keys()))

    print("\nFULL RAW STATISTICS:")
    print(json.dumps(stats, indent=4))

conn.close()
