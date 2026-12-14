import json
import time
from datetime import date, timedelta

from collectors.game_data import get_games

with open("data/division_one_teams.json", "r", encoding="utf-8") as f:
    d1_teams = {str(team_id) for team_id in json.load(f)}

current_date = date(2022, 5, 1)
end_date = date(2022, 5, 31)

total_events = 0
eligible_games = 0
failed_dates = []

while current_date <= end_date:
    date_string = current_date.strftime("%Y%m%d")

    try:
        games = get_games(date_string)
        total_events += len(games)

        for game in games:
            competitions = game.get("competitions", [])
            if not competitions:
                continue

            competitors = competitions[0].get("competitors", [])
            team_ids = {
                str(team.get("id"))
                for team in competitors
                if team.get("id") is not None
            }

            if team_ids & d1_teams:
                eligible_games += 1

    except Exception as error:
        failed_dates.append((date_string, str(error)))

    current_date += timedelta(days=1)
    time.sleep(0.1)

print("MAY 2022 COVERAGE")
print("=================")
print("Scoreboard events:", total_events)
print("Eligible D1 games:", eligible_games)
print("Failed dates:", len(failed_dates))
print("Failures:", failed_dates)
