
import json
from pathlib import Path

from collectors.game_data import get_games

BASE_DIR = Path(__file__).resolve().parent
D1_PATH = BASE_DIR / "data" / "division_one_teams.json"

with open(D1_PATH, "r", encoding="utf-8") as file:
    d1_ids = {str(team_id) for team_id in json.load(file)}

TEST_DATES = [
    "20211109",
    "20221107",
    "20231106",
    "20241104",
    "20251103",
    "20261102",
]

print("=" * 65)
print("HISTORICAL SCOREBOARD D1 SCOPE AUDIT")
print("=" * 65)
print("D1 team IDs:", len(d1_ids))

total_events = 0
both_d1 = 0
one_d1 = 0
zero_d1 = 0
unidentified = 0

for date in TEST_DATES:
    games = get_games(date)

    date_both = 0
    date_one = 0
    date_zero = 0
    date_unknown = 0

    print(f"\nDATE: {date} | Events: {len(games)}")

    for game in games:
        total_events += 1

        competitions = game.get("competitions", [])

        if not competitions:
            unidentified += 1
            date_unknown += 1
            continue

        competitors = competitions[0].get("competitors", [])

        team_ids = []

        for competitor in competitors:
            team = competitor.get("team", {})
            team_id = team.get("id")

            if team_id is None:
                team_id = competitor.get("id")

            if team_id is not None:
                team_ids.append(str(team_id))

        if len(team_ids) != 2:
            unidentified += 1
            date_unknown += 1
            continue

        d1_count = sum(team_id in d1_ids for team_id in team_ids)

        if d1_count == 2:
            both_d1 += 1
            date_both += 1
        elif d1_count == 1:
            one_d1 += 1
            date_one += 1
            print("  ONE D1 TEAM:", game.get("name"), team_ids)
        else:
            zero_d1 += 1
            date_zero += 1
            print("  NO D1 TEAMS:", game.get("name"), team_ids)

    print(
        f"Both D1: {date_both} | "
        f"One D1: {date_one} | "
        f"Neither D1: {date_zero} | "
        f"Unidentified: {date_unknown}"
    )

print("\n" + "=" * 65)
print("TOTAL RESULTS")
print("=" * 65)
print("Events:", total_events)
print("Both teams D1:", both_d1)
print("Only one team D1:", one_d1)
print("Neither team D1:", zero_d1)
print("Unidentified:", unidentified)
