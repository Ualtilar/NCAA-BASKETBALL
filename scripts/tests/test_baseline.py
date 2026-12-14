import sqlite3
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BASE_DIR / "data" / "scouting.db"

print("Database path:", DB_PATH)
print("Database file exists:", DB_PATH.exists())

conn = sqlite3.connect(DB_PATH)

rows = conn.execute("""
    SELECT
        pgs.game_id,
        g.status,
        COUNT(*) AS total_records,

        SUM(CASE
            WHEN json_extract(pgs.stats_json, '$.MIN') IS NOT NULL
            THEN 1 ELSE 0
        END) AS records_with_minutes,

        SUM(CASE
            WHEN json_extract(pgs.stats_json, '$.MIN') IS NULL
             AND json_extract(pgs.stats_json, '$.did_not_play') = 0
            THEN 1 ELSE 0
        END) AS missing_without_dnp,

        SUM(CASE
            WHEN json_extract(pgs.stats_json, '$.did_not_play') = 1
            THEN 1 ELSE 0
        END) AS dnp_records

    FROM player_game_stats pgs
    JOIN games g
        ON pgs.game_id = g.game_id

    GROUP BY pgs.game_id, g.status

    HAVING missing_without_dnp > 0

    ORDER BY missing_without_dnp DESC
""").fetchall()

print("\nGAME-LEVEL STATISTICS COMPLETENESS")
print("=" * 85)

for row in rows:
    print(
        f"Game: {row[0]} | Status: {row[1]} | "
        f"Total: {row[2]} | With minutes: {row[3]} | "
        f"Missing: {row[4]} | DNP: {row[5]}"
    )

conn.close()
