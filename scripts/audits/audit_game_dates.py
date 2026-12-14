import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
conn = sqlite3.connect(BASE_DIR / "data" / "scouting.db")

print("\nGAME COLLECTION BY DATE")
print("=" * 60)

for row in conn.execute("""
    SELECT
        substr(game_id, 1, 6) AS game_prefix,
        COUNT(*) AS total_games,
        SUM(CASE WHEN completed = 1 THEN 1 ELSE 0 END) AS completed_games
    FROM games
    GROUP BY game_prefix
    ORDER BY game_prefix
"""):
    print(row)

print("\nGAME TABLE SCHEMA")
print("=" * 60)

for row in conn.execute("PRAGMA table_info(games)"):
    print(row)

conn.close()
