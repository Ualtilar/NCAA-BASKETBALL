import sqlite3
import json
from pathlib import Path

conn = sqlite3.connect("data/historical_scouting.db")

print("1. DIVISION I REGISTRY")
path = Path("data/division_one_teams.json")

with path.open(encoding="utf-8") as f:
    registry = json.load(f)

print("Registry type:", type(registry).__name__)

if isinstance(registry, dict):
    print("Registry keys:", list(registry.keys())[:15])
    teams = registry.get("teams", registry)
else:
    teams = registry

print("Registry sample:", str(teams)[:1200])

print("\n2. HISTORICAL TEAMS TABLE")
for name in ["Duke", "Kansas", "Auburn", "Arizona", "North Carolina", "Air Force"]:
    rows = conn.execute(
        "SELECT team_id, team_name FROM teams WHERE team_name LIKE ?",
        (f"%{name}%",)
    ).fetchall()
    print(name, rows)

print("\n3. PLAYER RECORD TEAM IDS")
for name in ["Duke", "Kansas", "Auburn", "Arizona", "North Carolina", "Air Force"]:
    rows = conn.execute("""
        SELECT DISTINCT espn_team_id, team_name, COUNT(*)
        FROM player_game_stats
        WHERE team_name LIKE ?
        GROUP BY espn_team_id, team_name
    """, (f"%{name}%",)).fetchall()
    print(name, rows)

conn.close()
