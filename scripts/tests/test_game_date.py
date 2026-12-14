from collectors.game_data import get_games

games = get_games()

print("DATE FIELD TEST")
print("=" * 40)

for game in games[:5]:
    print(
        "Game:", game.get("id"),
        "| Date:", game.get("date")
    )
