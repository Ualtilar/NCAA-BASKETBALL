
import json
from pathlib import Path

from collectors.game_data import get_games

BASE_DIR = Path(__file__).resolve().parent
D1_FILE = BASE_DIR / "data" / "division_one_teams.json"

with open(D1_FILE, "r", encoding="utf-8") as file:
    D1_TEAMS = {str(team_id) for team_id in json.load(file)}

DATES = [
    "20211109",
    "20221107",
    "20231106",
    "20241104",
    "20251103",
    "20261102",
]

total_events = 0
eligible_games = 0
both_d1 = 0
one_d1 = 0
neither_d1 = 0
missing_team_ids = 0

print("=" * 60)
print("D1 GAME FILTER VALIDATION")
print("=" * 60)

for date in DATES:
    games = get_games(date)

    date_eligible = 0
    date_both = 0
    date_one = 0
    date_neither = 0

    for game in games:
        competitors = (
            game.get("competitions", [{}])[0]
            .get("competitors", [])
        )

        team_ids = [
            str(team.get("id"))
            for team in competitors
            if team.get("id") is not None
        ]

        if len(team_ids) != 2:
            missing_team_ids += 1
            continue

        d1_count = sum(
            team_id in D1_TEAMS
            for team_id in team_ids
        )

        total_events += 1

        if d1_count == 2:
            date_both += 1
        elif d1_count == 1:
            date_one += 1
        else:
            date_neither += 1

        if d1_count >= 1:
            date_eligible += 1

    eligible_games += date_eligible
    both_d1 += date_both
    one_d1 += date_one
    neither_d1 += date_neither

    print(
        f"{date}: "
        f"All={len(games)}, "
        f"Eligible={date_eligible}, "
        f"Both D1={date_both}, "
        f"One D1={date_one}, "
        f"Neither={date_neither}"
    )

print("\n" + "=" * 60)
print("TOTALS")
print("=" * 60)
print("Total events:", total_events)
print("Eligible D1 games:", eligible_games)
print("Both teams D1:", both_d1)
print("One team D1:", one_d1)
print("Neither team D1:", neither_d1)
print("Events with missing team IDs:", missing_team_ids)

print("\nD1 FILTER:", "PASS" if eligible_games == both_d1 + one_d1 else "FAIL")
