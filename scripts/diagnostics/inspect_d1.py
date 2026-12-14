
import requests
import re
import json
from pathlib import Path

BASE_URL = (
    "https://sports.core.api.espn.com/v2/sports/"
    "basketball/leagues/mens-college-basketball"
)

SEASON = 2027
SEASON_TYPE = 2

session = requests.Session()

# Get the conferences inside Division I (group 50).
url = (
    f"{BASE_URL}/seasons/{SEASON}/types/"
    f"{SEASON_TYPE}/groups/50/children"
)

response = session.get(
    url,
    params={"limit": 1000},
    timeout=30
)
response.raise_for_status()

conference_items = response.json().get("items", [])

print("CONFERENCES FOUND:", len(conference_items))

division_one_teams = set()

# Get the teams belonging to each Division I conference.
for conference in conference_items:

    reference = conference.get("$ref")

    if not reference:
        continue

    response = session.get(reference, timeout=30)
    response.raise_for_status()

    conference_data = response.json()
    conference_name = conference_data.get("name", "Unknown")

    teams_url = (
        f"{BASE_URL}/seasons/{SEASON}/types/"
        f"{SEASON_TYPE}/groups/"
        f"{conference_data['id']}/teams"
    )

    response = session.get(
        teams_url,
        params={"limit": 500},
        timeout=30
    )
    response.raise_for_status()

    team_items = response.json().get("items", [])

    for item in team_items:
        team_ref = item.get("$ref", "")
        match = re.search(r"/teams/(\d+)", team_ref)

        if match:
            division_one_teams.add(match.group(1))

print("\nDIVISION I TEAMS FOUND:", len(division_one_teams))

test_ids = {
    "356": "Illinois",
    "2441": "New Haven",
    "171": "Columbia",
    "150": "Duke"
}

print("\nTEST RESULTS:")

for team_id, name in test_ids.items():

    status = (
        "DIVISION I"
        if team_id in division_one_teams
        else "NOT FOUND IN DIVISION I"
    )

    print(name, team_id, "|", status)
output_path = Path(__file__).resolve().parent / "data" / "division_one_teams.json"

output_path.parent.mkdir(exist_ok=True)

with open(output_path, "w", encoding="utf-8") as file:
    json.dump(sorted(division_one_teams), file, indent=4)

print("\nSaved Division I team IDs to:", output_path)
