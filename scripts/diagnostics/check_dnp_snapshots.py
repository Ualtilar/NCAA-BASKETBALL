import sqlite3
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BASE_DIR / "data" / "scouting.db"

conn = sqlite3.connect(DB_PATH)

game_id = "401927393"
player_ids = [
    "4683629",
    "5175356",
    "5177359",
    "5458223",
    "5472047",
    "5472049",
    "5472060",
    "5472061",
    "5472062",
    "5472068",
]

for player_id in player_ids:
    print("\nPLAYER:", player_id)

    current = conn.execute("""
        SELECT stats_json
        FROM player_game_stats
        WHERE game_id = ? AND player_id = ?
    """, (game_id, player_id)).fetchone()

    if current:
        data = json.loads(current[0])
        print("CURRENT DNP:", data.get("did_not_play"))
    else:
        print("CURRENT RECORD: NOT FOUND")

    snapshots = conn.execute("""
        SELECT captured_at, stats_json
        FROM live_snapshots
        WHERE game_id = ? AND player_id = ?
        ORDER BY captured_at
    """, (game_id, player_id)).fetchall()

    for captured_at, stats_json in snapshots:
        data = json.loads(stats_json)
        print(
            "SNAPSHOT:",
            captured_at,
            "| DNP:",
            data.get("did_not_play"),
            "| MIN:",
            data.get("MIN")
        )

conn.close()
