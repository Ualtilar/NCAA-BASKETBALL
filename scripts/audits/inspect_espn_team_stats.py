import requests
import json

GAMES = [
    "401365617",
    "401372390",
    "401402051",
    "401500555",
    "401484848",
    "401483260",
    "401574643",
    "401602103",
]

URL = (
    "https://site.api.espn.com/apis/site/v2/sports/"
    "basketball/mens-college-basketball/summary"
)

for game_id in GAMES:
    print("\n" + "=" * 90)
    print("GAME:", game_id)

    response = requests.get(
        URL,
        params={"event": game_id},
        timeout=30
    )
    response.raise_for_status()
    data = response.json()

    boxscore = data.get("boxscore", {})

    print("\nBOX SCORE KEYS:")
    print(list(boxscore.keys()))

    print("\nTEAM STATISTICS:")
    for team in boxscore.get("teams", []):
        print("\nTEAM:", team.get("team", {}).get("displayName"))
        print("TEAM ID:", team.get("team", {}).get("id"))
        print(json.dumps(team.get("statistics"), indent=2))

    print("\nPLAYER GROUP STRUCTURE:")
    for team in boxscore.get("players", []):
        print("\nTEAM:", team.get("team", {}).get("displayName"))
        for group in team.get("statistics", []):
            print("GROUP:", group.get("name"))
            print("LABELS:", group.get("labels"))
            print("TOTALS:", group.get("totals"))

    print("\n" + "-" * 90)

print("\nAUDIT COMPLETE. NO DATABASE CHANGES MADE.")
