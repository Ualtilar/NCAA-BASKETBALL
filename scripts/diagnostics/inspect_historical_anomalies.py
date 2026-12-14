
from collectors.game_data import get_game_data

GAMES = {
    "401365239": "Central Connecticut vs Quinnipiac",
    "401370125": "Detroit Mercy vs Louisville",
    "401372298": "UIC vs Loyola Chicago",
    "401376738": "Bradley vs Brown",
}

for game_id, name in GAMES.items():
    print("\n" + "=" * 70)
    print(name, "|", game_id)
    print("=" * 70)

    data = get_game_data(game_id)

    boxscore = data.get("boxscore") or {}
    sections = boxscore.get("players") or []

    for section_index, section in enumerate(sections):
        print(f"\nSECTION {section_index + 1}")
        print("Team:", section.get("team", {}).get("displayName"))

        for group in section.get("statistics", []):
            labels = group.get("labels", [])
            athletes = group.get("athletes", [])

            print("Statistic labels:", labels)
            print("Athletes:", len(athletes))

            for athlete_entry in athletes:
                athlete = athlete_entry.get("athlete") or {}

                if not athlete.get("id"):
                    print("\nMISSING ID RECORD:")
                    print("Athlete object:", athlete)
                    print("Stats:", athlete_entry.get("stats"))
                    print("Did not play:", athlete_entry.get("didNotPlay"))

    print("\nTOTAL PBP EVENTS:", len(data.get("plays") or []))
