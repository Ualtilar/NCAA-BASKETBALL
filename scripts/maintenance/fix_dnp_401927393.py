
import sqlite3
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BASE_DIR / "data" / "scouting.db"

GAME_ID = "401927393"

TARGET_IDS = {
    "4683629", "5175356", "5177359", "5458223",
    "5472047", "5472049", "5472060", "5472061",
    "5472062", "5472068",
}

conn = sqlite3.connect(DB_PATH)

try:
    conn.execute("BEGIN")

    rows = conn.execute("""
        SELECT player_id, stats_json
        FROM player_game_stats
        WHERE game_id = ?
    """, (GAME_ID,)).fetchall()

    updated = 0

    for player_id, stats_json in rows:
        if player_id not in TARGET_IDS:
            continue

        stats = json.loads(stats_json)
        stats["did_not_play"] = True

        conn.execute("""
            UPDATE player_game_stats
            SET stats_json = ?
            WHERE game_id = ? AND player_id = ?
        """, (
            json.dumps(stats, default=str),
            GAME_ID,
            player_id
        ))

        updated += 1

    if updated != 10:
        raise RuntimeError(
            f"Expected 10 records, found {updated}. "
            "Rolling back."
        )

    conn.commit()
    print(f"Successfully corrected {updated} DNP records.")

except Exception:
    conn.rollback()
    raise

finally:
    conn.close()
