
import requests
from datetime import datetime

BASE_URL = (
    "https://site.api.espn.com/apis/site/v2/sports/"
    "basketball/mens-college-basketball/scoreboard"
)

def get_scoreboard(date=None):
    params = {
        "groups": 50,
        "limit": 500,
    }

    if date:
        params["dates"] = date

    response = requests.get(
        BASE_URL,
        params=params,
        timeout=20
    )
    response.raise_for_status()

    return response.json()


def get_games():
    today = datetime.now().strftime("%Y%m%d")
    data = get_scoreboard(today)

    games = []

    for event in data.get("events", []):
        competition = event["competitions"][0]
        competitors = competition["competitors"]

        home = next(
            (team for team in competitors
             if team.get("homeAway") == "home"),
            {}
        )

        away = next(
            (team for team in competitors
             if team.get("homeAway") == "away"),
            {}
        )

        games.append({
            "game_id": event["id"],
            "name": event.get("name"),
            "status": event.get("status", {})
                            .get("type", {})
                            .get("detail"),
            "home_team": home.get("team", {}).get("displayName"),
            "away_team": away.get("team", {}).get("displayName"),
            "home_score": home.get("score"),
            "away_score": away.get("score"),
        })

    return games


if __name__ == "__main__":
    for game in get_games():
        print(game)
