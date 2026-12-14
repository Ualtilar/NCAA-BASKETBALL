import sqlite3
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BASE_DIR / "data" / "scouting.db"

conn = sqlite3.connect(DB_PATH)

game_id = "401927393"

rows = conn.execute("""
    SELECT player_id, stats_json
    FROM player_game_stats
    WHERE game_id = ?
""", (game_id,)).fetchall()

print("GAME:", game_id)
print("DATABASE RECORDS:", len(rows))

for player_id, stats_json in rows:
    data = json.loads(stats_json)

    if data.get("did_not_play") or not data.get("MIN"):
        print(
            data.get("player"),
            "| ID:", player_id,
            "| DNP:", data.get("did_not_play"),
            "| MIN:", data.get("MIN")
        )

conn.close()
