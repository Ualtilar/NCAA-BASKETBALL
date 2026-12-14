
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
conn = sqlite3.connect(BASE_DIR / "data" / "scouting.db")

print("\nGAME COLLECTION AUDIT")
print("=" * 50)

print("\nGAME STATUS")

for status, count in conn.execute("""
    SELECT status, COUNT(*)
    FROM games
    GROUP BY status
"""):
    print(f"{status}: {count}")

print("\nDATABASE TOTALS")

for query, label in [
    ("SELECT COUNT(*) FROM games", "Games"),
    ("SELECT COUNT(*) FROM player_game_stats", "Player-game records"),
    ("SELECT COUNT(DISTINCT player_id) FROM player_game_stats", "Unique players"),
    ("SELECT COUNT(DISTINCT game_id) FROM player_game_stats", "Games with player statistics"),
    ("SELECT COUNT(*) FROM live_snapshots", "Live snapshots"),
    ("SELECT COUNT(*) FROM play_events", "Play-by-play events")
]:
    print(f"{label}: {conn.execute(query).fetchone()[0]}")

print("\nPLAYER RECORDS PER GAME")

for game_id, count in conn.execute("""
    SELECT game_id, COUNT(*) AS player_records
    FROM player_game_stats
    GROUP BY game_id
    ORDER BY player_records DESC
    LIMIT 10
"""):
    print(f"{game_id}: {count} player records")

conn.close()
