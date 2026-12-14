import sqlite3
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BASE_DIR / "data" / "scouting.db"

TARGET_IDS = {
    "4683629", "5175356", "5177359", "5458223",
    "5472047", "5472049", "5472060", "5472061",
    "5472062", "5472068",
}

conn = sqlite3.connect(DB_PATH)

rows = conn.execute("""
    SELECT player_id, stats_json
    FROM player_game_stats
    WHERE game_id = ?
""", ("401927393",)).fetchall()

print("DATABASE:", DB_PATH)
print("\nCURRENT RECORDS")

for player_id, stats_json in rows:
    if player_id in TARGET_IDS:
        stats = json.loads(stats_json)
        print(
            stats.get("player"),
            "| ID:", player_id,
            "| DNP:", repr(stats.get("did_not_play")),
            "| MIN:", stats.get("MIN")
        )

conn.close()
