
import sqlite3
import json
from pathlib import Path
from collections import Counter

BASE_DIR = Path(__file__).resolve().parent

with open(BASE_DIR / "data" / "division_one_teams.json", encoding="utf-8") as f:
    d1_teams = {str(x) for x in json.load(f)}

conn = sqlite3.connect(BASE_DIR / "data" / "scouting.db")

rows = conn.execute("""
    SELECT player_id, team_name, espn_team_id, stats_json
    FROM player_game_stats
""").fetchall()

print("TOTAL RECORDS:", len(rows))
print("D-I TEAM IDS IN FILE:", len(d1_teams))

team_counts = Counter()
minute_formats = Counter()
d1_records = 0
played_records = 0
d1_played_records = 0

for player_id, team_name, team_id, raw in rows:
    if str(team_id) in d1_teams:
        d1_records += 1
        team_counts[(team_name, str(team_id))] += 1

    try:
        stats = json.loads(raw)
    except (TypeError, json.JSONDecodeError):
        continue

    minutes = stats.get("minutes")

    minute_formats[str(minutes)] += 1

    try:
        if isinstance(minutes, str) and ":" in minutes:
            parts = minutes.split(":")
            value = float(parts[0]) + float(parts[1]) / 60
        else:
            value = float(minutes or 0)
    except (ValueError, TypeError):
        value = 0

    if value > 0 and not stats.get("did_not_play", False):
        played_records += 1

        if str(team_id) in d1_teams:
            d1_played_records += 1

print("\nD-I RECORDS:", d1_records)
print("ALL PLAYED RECORDS:", played_records)
print("D-I PLAYED RECORDS:", d1_played_records)

print("\nMOST COMMON MINUTES VALUES:")
for value, count in minute_formats.most_common(20):
    print(repr(value), ":", count)

print("\nMOST COMMON D-I TEAMS:")
for team, count in team_counts.most_common(20):
    print(team, ":", count)

conn.close()
