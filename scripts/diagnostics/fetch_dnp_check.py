
import json
import urllib.request
import urllib.error

GAME_ID = "401927393"

PLAYER_IDS = {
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
}

URL = (
    "https://site.api.espn.com/apis/site/v2/"
    "sports/basketball/mens-college-basketball/"
    f"summary?event={GAME_ID}"
)

print("FETCHING ESPN GAME DATA")
print("Game:", GAME_ID)
print("URL:", URL)

try:
    request = urllib.request.Request(
        URL,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))

except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
    print("FETCH FAILED:", error)
    raise SystemExit(1)

boxscore = data.get("boxscore", {})
teams = boxscore.get("players", [])

print("\nTEAMS FOUND:", len(teams))

found = set()

for team in teams:
    team_name = team.get("team", {}).get("displayName")

    for stat_group in team.get("statistics", []):
        for entry in stat_group.get("athletes", []):
            athlete = entry.get("athlete", {})
            player_id = str(athlete.get("id", ""))

            if player_id not in PLAYER_IDS:
                continue

            found.add(player_id)

            print("\nPLAYER:", athlete.get("displayName"))
            print("ID:", player_id)
            print("TEAM:", team_name)
            print("didNotPlay:", repr(entry.get("didNotPlay")))
            print("active:", repr(entry.get("active")))
            print("stats:", entry.get("stats"))

print("\n================================")
print("DNP FETCH DIAGNOSTIC SUMMARY")
print("================================")
print("Target players:", len(PLAYER_IDS))
print("Players found:", len(found))
print("Players missing:", len(PLAYER_IDS - found))

if PLAYER_IDS - found:
    print("Missing IDs:", sorted(PLAYER_IDS - found))
