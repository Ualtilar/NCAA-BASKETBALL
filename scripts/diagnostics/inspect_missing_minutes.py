import json
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

with open(
    BASE_DIR / "data" / "division_one_teams.json",
    "r",
    encoding="utf-8"
) as f:
    d1_teams = {str(x) for x in json.load(f)}

conn = sqlite3.connect(BASE_DIR / "data" / "scouting.db")

rows = conn.execute("""
    SELECT
        p.player_name,
        p.player_id,
        pgs.game_id,
        pgs.team_name,
        pgs.stats_json
    FROM players p
    JOIN player_game_stats pgs
        ON p.player_id = pgs.player_id
""").fetchall()

count = 0

for name, player_id, game_id, team, stats_json in rows:
    try:
        stats = json.loads(stats_json)
    except (json.JSONDecodeError, TypeError):
        continue

    if str(stats.get("espn_team_id")) not in d1_teams:
        continue

    if stats.get("MIN") is None:
        print("\nPLAYER:", name)
        print("ID:", player_id)
        print("GAME:", game_id)
        print("TEAM:", team)
        print("DNP:", stats.get("did_not_play"))
        print("RAW STATS:", stats)

        count += 1

        if count >= 5:
            break

print("\nMISSING-MINUTE EXAMPLES:", count)

conn.close()
