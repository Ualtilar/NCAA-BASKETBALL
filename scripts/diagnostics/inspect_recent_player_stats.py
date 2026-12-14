
from database.db import connect
import json

conn = connect()

rows = conn.execute("""
    SELECT
        p.player_name,
        pgs.stats_json
    FROM player_game_stats pgs
    JOIN players p ON p.player_id = pgs.player_id
    JOIN games g ON g.game_id = pgs.game_id
    WHERE substr(g.game_date, 1, 10)
        IN ('2026-12-05', '2026-12-06')
    LIMIT 5
""").fetchall()

for name, stats_json in rows:
    print("\nPLAYER:", name)
    print("RAW STATS:", stats_json)

    try:
        stats = json.loads(stats_json)
        print("AVAILABLE FIELDS:", list(stats.keys()))
    except Exception as e:
        print("JSON ERROR:", e)

conn.close()
