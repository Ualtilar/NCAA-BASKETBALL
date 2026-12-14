
import requests
import json

GAME_IDS = [
    "401405902",
    "401408597",
    "401484842",
    "401598912",
]

BASE_URL = (
    "https://site.api.espn.com/apis/site/v2/sports/"
    "basketball/mens-college-basketball/summary"
)

for game_id in GAME_IDS:
    print("\n" + "=" * 90)
    print("GAME:", game_id)
    print("=" * 90)

    try:
        response = requests.get(
            BASE_URL,
            params={"event": game_id},
            timeout=30,
        )
        response.raise_for_status()
        data = response.json()

        header = data.get("header", {})
        competition = header.get("competitions", [{}])[0]

        print("\nOFFICIAL COMPETITORS")
        for competitor in competition.get("competitors", []):
            team = competitor.get("team", {})
            print(
                team.get("displayName"),
                "| ID:", team.get("id"),
                "|", competitor.get("homeAway"),
            )

        print("\nCOMPLETE BOXSCORE PLAYER ENTRIES")

        for team_box in data.get("boxscore", {}).get("players", []):
            team = team_box.get("team", {})

            print("\n" + "-" * 80)
            print("BOXSCORE TEAM:", team.get("displayName"))
            print("TEAM ID:", team.get("id"))

            for group in team_box.get("statistics", []):
                labels = group.get("labels", [])

                print("\nSTAT GROUP:", group.get("name"))
                print("LABELS:", labels)

                for entry in group.get("athletes", []):
                    athlete = entry.get("athlete", {})

                    print("\nPLAYER:", athlete.get("displayName"))
                    print("PLAYER ID:", athlete.get("id"))
                    print("STARTER:", entry.get("starter"))
                    print("DID NOT PLAY:", entry.get("didNotPlay"))
                    print("EJECTED:", entry.get("ejected"))
                    print("STATS:", entry.get("stats"))

        print("\nGAME:", game_id, "SUCCESSFULLY INSPECTED")

    except Exception as exc:
        print("ERROR:", repr(exc))
