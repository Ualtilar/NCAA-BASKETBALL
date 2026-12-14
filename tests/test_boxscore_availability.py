
from collectors.game_data import get_games

date_string = "20241120"

games = get_games(date_string)

completed = []
scheduled = []
other = []

for game in games:
    status = (
        game.get("status", {})
        .get("type", {})
        .get("state", "unknown")
    )

    competitions = game.get("competitions", [])
    competition = competitions[0] if competitions else {}

    boxscore_available = competition.get("boxscoreAvailable")
    play_by_play_available = competition.get("playByPlayAvailable")

    record = {
        "id": game.get("id"),
        "name": game.get("name"),
        "status": status,
        "boxscoreAvailable": boxscore_available,
        "playByPlayAvailable": play_by_play_available,
    }

    if status == "post":
        completed.append(record)
    elif status == "pre":
        scheduled.append(record)
    else:
        other.append(record)

print("=" * 65)
print("ESPN HISTORICAL SCOREBOARD AVAILABILITY AUDIT")
print("=" * 65)

print(f"Date: {date_string}")
print(f"Total events: {len(games)}")
print(f"Completed: {len(completed)}")
print(f"Scheduled: {len(scheduled)}")
print(f"Other statuses: {len(other)}")

print("\nCOMPLETED GAME AVAILABILITY")
for game in completed:
    print(game)

print("\nSCHEDULED GAME EXAMPLES")
for game in scheduled[:5]:
    print(game)

print("\nOTHER STATUS EXAMPLES")
for game in other[:5]:
    print(game)
