
import time
from datetime import date, timedelta
from collections import Counter

from collectors.game_data import get_games

D1_FILE = "data/division_one_teams.json"

import json

with open(D1_FILE, "r", encoding="utf-8") as file:
    D1_TEAMS = {str(team_id) for team_id in json.load(file)}

START_DATE = date(2021, 11, 1)
END_DATE = date(2022, 4, 30)

total_events = 0
eligible_games = 0
completed_eligible = 0
both_d1 = 0
one_d1 = 0
neither_d1 = 0

failed_dates = []
missing_team_ids = 0
duplicate_game_ids = []
seen_game_ids = set()

monthly = Counter()

print("=" * 65)
print("2021-22 FULL-SEASON SCHEDULE AUDIT")
print("=" * 65)

current_date = START_DATE

while current_date <= END_DATE:
    date_string = current_date.strftime("%Y%m%d")

    try:
        games = get_games(date_string)
    except Exception as error:
        failed_dates.append((date_string, str(error)))
        print(f"REQUEST FAILED: {date_string} | {error}")
        current_date += timedelta(days=1)
        time.sleep(0.1)
        continue

    for game in games:
        total_events += 1

        game_id = str(game.get("id"))

        if game_id in seen_game_ids:
            duplicate_game_ids.append(game_id)
        else:
            seen_game_ids.add(game_id)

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

        if d1_count == 0:
            neither_d1 += 1
            continue

        eligible_games += 1

        if d1_count == 2:
            both_d1 += 1
        else:
            one_d1 += 1

        status = (
            game.get("status", {})
            .get("type", {})
            .get("state", "unknown")
        )

        if status == "post":
            completed_eligible += 1

        monthly[current_date.strftime("%Y-%m")] += 1

    if current_date.day == 1:
        print(
            f"Scanned through {date_string} | "
            f"Eligible games so far: {eligible_games}"
        )

    current_date += timedelta(days=1)
    time.sleep(0.1)

print("\n" + "=" * 65)
print("SEASON AUDIT RESULTS")
print("=" * 65)

print("Total scoreboard events:", total_events)
print("Eligible D1 games:", eligible_games)
print("Completed eligible games:", completed_eligible)
print("Both teams D1:", both_d1)
print("One team D1:", one_d1)
print("Neither team D1:", neither_d1)
print("Missing team IDs:", missing_team_ids)
print("Duplicate game IDs:", len(duplicate_game_ids))
print("Failed dates:", len(failed_dates))

print("\nMONTHLY D1 GAME COUNTS")

for month, count in sorted(monthly.items()):
    print(f"{month}: {count}")

if failed_dates:
    print("\nFAILED DATE DETAILS")
    for item in failed_dates:
        print(item)

if duplicate_game_ids:
    print("\nDUPLICATE GAME IDS")
    print(duplicate_game_ids[:20])

print("\n" + "=" * 65)

if not failed_dates and not duplicate_game_ids and missing_team_ids == 0:
    print("RESULT: SCHEDULE AUDIT PASSED")
else:
    print("RESULT: INVESTIGATION REQUIRED")

print("=" * 65)
