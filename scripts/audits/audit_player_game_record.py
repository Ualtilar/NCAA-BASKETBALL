
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "data" / "scouting.db"

conn = sqlite3.connect(DB_PATH)

print("\nDUPLICATE PLAYER-GAME RECORD AUDIT")
print("=" * 55)

duplicates = conn.execute("""
    SELECT
        player_id,
        game_id,
        COUNT(*) AS records
    FROM player_game_stats
    GROUP BY player_id, game_id
    HAVING COUNT(*) > 1
    ORDER BY records DESC
    LIMIT 20
""").fetchall()

print("Duplicate player-game combinations:", len(duplicates))

for row in duplicates:
    print(row)

print("\nLATEST DATABASE INSERTIONS")
print("=" * 55)

recent = conn.execute("""
    SELECT
        pgs.id,
        pgs.player_id,
        p.player_name,
        pgs.game_id,
        g.game_date
    FROM player_game_stats pgs
    LEFT JOIN players p
        ON p.player_id = pgs.player_id
    LEFT JOIN games g
        ON g.game_id = pgs.game_id
    ORDER BY pgs.id DESC
    LIMIT 20
""").fetchall()

for row in recent:
    print(row)

conn.close()
