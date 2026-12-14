
import requests
import json

BASE_URL = (
    "https://site.api.espn.com/apis/site/v2/sports/"
    "basketball/mens-college-basketball"
)

game_id = "401927393"

response = requests.get(
    f"{BASE_URL}/summary",
    params={"event": game_id},
    timeout=20
)

response.raise_for_status()
data = response.json()

for team in data.get("boxscore", {}).get("players", []):
    team_name = team.get("team", {}).get("displayName")

    print(f"\n{'=' * 70}")
    print(f"TEAM: {team_name}")
    print("=" * 70)

    for group in team.get("statistics", []):
        labels = group.get("labels", [])

        print("STAT LABELS:", labels)

        for athlete in group.get("athletes", []):
            player = athlete.get("athlete", {})
            stats = athlete.get("stats", [])

            if not stats:
                print("\nEMPTY STAT RECORD:")
                print(json.dumps(athlete, indent=2))

            elif len(stats) != len(labels):
                print("\nSTAT LENGTH MISMATCH:")
                print("PLAYER:", player.get("displayName"))
                print("LABELS:", labels)
                print("STATS:", stats)

            else:
                print(
                    f"{player.get('displayName')} | "
                    f"Stats: {len(stats)} | "
                    f"DNP: {athlete.get('didNotPlay')}"
                )
