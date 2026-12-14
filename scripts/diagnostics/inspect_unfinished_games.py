
from collectors.game_data import get_games, get_game_data

GAME_ID = "401726454"

print("FETCHING ESPN GAME SUMMARY")
print("=" * 60)

try:
    data = get_game_data(GAME_ID)

    print("Summary keys:", list(data.keys()))

    header = data.get("header", {})
    print("\nHEADER:")
    print(header)

    game_info = data.get("gameInfo", {})
    print("\nGAME INFO:")
    print(game_info)

    boxscore = data.get("boxscore", {})
    print("\nBOXSCORE:")
    print("Players sections:", len(boxscore.get("players", [])))

    competitions = header.get("competitions", [])
    if competitions:
        print("\nCOMPETITION:")
        print(competitions[0])

except Exception as error:
    print("SUMMARY ERROR:", repr(error))


print("\nCHECKING SCOREBOARD EVENT")
print("=" * 60)

try:
    games = get_games("20241119")

    for game in games:
        if str(game.get("id")) == GAME_ID:
            print("FOUND EVENT:")
            print(game)
            break
    else:
        print("Event not found on November 19, 2024.")

except Exception as error:
    print("SCOREBOARD ERROR:", repr(error))
