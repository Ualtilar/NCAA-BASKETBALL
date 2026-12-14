
import time

from collectors.game_data import (
    get_games,
    get_game_data,
    extract_players,
    extract_plays
)

SEASON_TEST_DATES = {
    "2021-22": "20211109",
    "2022-23": "20221107",
    "2023-24": "20231106",
    "2024-25": "20241104",
    "2025-26": "20251103",
    "2026-27": "20261102",
}

print("=" * 70)
print("SIX-SEASON HISTORICAL RETRIEVAL TEST")
print("=" * 70)

for season, test_date in SEASON_TEST_DATES.items():

    print(f"\n{'-' * 60}")
    print(f"SEASON: {season} | DATE: {test_date}")
    print("-" * 60)

    try:
        games = get_games(test_date)

        completed = [
            game for game in games
            if (
                game.get("status", {})
                .get("type", {})
                .get("state") == "post"
            )
        ]

        print("Scoreboard games:", len(games))
        print("Completed games:", len(completed))

        if not completed:
            print("RESULT: NO COMPLETED GAMES ON TEST DATE")
            continue

        game = completed[0]
        game_id = str(game["id"])

        data = get_game_data(game_id)

        players = extract_players(data, game_id)
        plays = extract_plays(data, game_id)

        player_ids = [
            str(p["player_id"])
            for p in players
            if p.get("player_id")
        ]

        duplicates = len(player_ids) - len(set(player_ids))

        dnp_count = sum(
            1 for p in players
            if p.get("did_not_play")
        )

        missing_ids = sum(
            1 for p in players
            if not p.get("player_id")
        )

        print("Selected game:", game.get("name"))
        print("Game ID:", game_id)
        print("Player records:", len(players))
        print("Unique player IDs:", len(set(player_ids)))
        print("Duplicate IDs:", duplicates)
        print("Missing IDs:", missing_ids)
        print("DNP records:", dnp_count)
        print("Play-by-play events:", len(plays))

        if not players:
            print("RESULT: FAIL - NO PLAYER RECORDS")
        elif duplicates or missing_ids:
            print("RESULT: REVIEW - PLAYER ID ISSUE")
        else:
            print("RESULT: PASS")

    except Exception as error:
        print("RESULT: FAILED")
        print("Error:", error)

    time.sleep(0.5)

print("\n" + "=" * 70)
print("SIX-SEASON PROBE FINISHED")
print("=" * 70)
