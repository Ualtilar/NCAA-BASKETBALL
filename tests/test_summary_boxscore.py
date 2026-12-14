
from collectors.game_data import get_games, get_game_data
from live_collector import get_game_status

DATE = "20211120"

games = get_games(DATE)
completed = [
    game for game in games
    if get_game_status(game) == "post"
]

print("=" * 65)
print("ESPN SUMMARY BOXSCORE VALIDATION")
print("=" * 65)

# Test five completed games
for game in completed[:30]:
    game_id = str(game["id"])
    name = game.get("name", "Unknown game")

    print(f"\nGAME: {name}")
    print(f"ID: {game_id}")

    try:
        data = get_game_data(game_id)

        boxscore = data.get("boxscore") or {}
        sections = boxscore.get("players") or []

        player_count = 0
        missing_ids = 0

        for section in sections:
            for statistic_group in section.get("statistics", []):
                athletes = statistic_group.get("athletes", [])

                for athlete in athletes:
                    player_count += 1
                    if not athlete.get("athlete", {}).get("id"):
                        missing_ids += 1

        plays = data.get("plays") or []

        print("Boxscore exists:", bool(boxscore))
        print("Player sections:", len(sections))
        print("Player records:", player_count)
        print("Missing player IDs:", missing_ids)
        print("Play-by-play events:", len(plays))

        if player_count > 0 and missing_ids == 0:
            print("RESULT: BOXSCORE DATA FOUND")
        else:
            print("RESULT: BOXSCORE NEEDS INVESTIGATION")

    except Exception as error:
        print("RESULT: REQUEST FAILED")
        print("Error:", error)
