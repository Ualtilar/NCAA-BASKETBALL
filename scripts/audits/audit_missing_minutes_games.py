
import json
import sqlite3
from pathlib import Path
from collections import Counter

DB_PATH = Path(__file__).resolve().parents[2] / "data" / "scouting.db"

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

rows = conn.execute("""
    SELECT
        pgs.game_id,
        pgs.team_name,
        pgs.stats_json,
        g.completed
    FROM player_game_stats pgs
    LEFT JOIN games g ON g.game_id = pgs.game_id
""").fetchall()

counts = Counter()
examples = {}

for row in rows:
    try:
        stats = json.loads(row["stats_json"])
    except (TypeError, json.JSONDecodeError):
        continue

    if stats.get("did_not_play") is False and stats.get("MIN") is None:
        status = (
            "completed" if row["completed"] == 1
            else "not_completed" if row["completed"] == 0
            else "missing_game"
        )

        counts[status] += 1
        examples.setdefault(status, Counter())[row["game_id"]] += 1

print("\nRECONCILIATION")
print("=" * 60)

for status, count in counts.items():
    print(f"{status}: {count}")

print(f"Total: {sum(counts.values())}")

for status, games in examples.items():
    print(f"\n{status.upper()} — affected games:")
    for game_id, count in games.most_common(15):
        print(f"  {game_id}: {count}")
        
print("\nMISSING-MINUTE NON-DNP RECORDS BY GAME")
print("=" * 60)

for game_id, count in counts.most_common(30):
    print(
        f"Game: {game_id} | "
        f"Team: {examples[game_id]} | "
        f"Records: {count}"
    )

print("\nSUMMARY")
print(f"Games affected: {len(counts)}")
print(f"Total records: {sum(counts.values())}")
print(f"Maximum in one game: {max(counts.values(), default=0)}")

conn.close()
