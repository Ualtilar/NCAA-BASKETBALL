
import requests
import pandas as pd
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

BASE_URL = (
    "https://site.api.espn.com/apis/site/v2/sports/"
    "basketball/mens-college-basketball"
)



def get_games(date=None):
    if date is None:
        date = datetime.now().strftime("%Y%m%d")

    response = requests.get(
        f"{BASE_URL}/scoreboard",
        params={
            "dates": date,
            "groups": 50,
            "limit": 500
        },
        timeout=20
    )

    response.raise_for_status()
    return response.json().get("events", [])

def get_game_data(game_id):
    response = requests.get(
        f"{BASE_URL}/summary",
        params={"event": game_id},
        timeout=20
    )

    response.raise_for_status()
    return response.json()




def extract_players(data, game_id):
    rows = []

    boxscore = data.get("boxscore", {})

    for team in boxscore.get("players", []):
        team_info = team.get("team", {})

        team_name = team_info.get("displayName")
        espn_team_id = team_info.get("id")

        for stat_group in team.get("statistics", []):
            labels = stat_group.get("labels", [])

            for athlete in stat_group.get("athletes", []):
                stats = athlete.get("stats", [])
                player = athlete.get("athlete", {})

                # Read ESPN's explicit participation status.
                did_not_play = athlete.get("didNotPlay")

                # Preserve missing status as unknown.
                if did_not_play is not None:
                    did_not_play = bool(did_not_play)

                row = {
                    "game_id": game_id,
                    "team": team_name,
                    "espn_team_id": (
                        str(espn_team_id)
                        if espn_team_id is not None else None
                    ),
                    "player_id": player.get("id"),
                    "player": (
                        player.get("displayName")
                        or player.get("shortName")
                    ),
                    "position": player.get("position", {}).get("abbreviation"),
                    "starter": athlete.get("starter"),
                    "did_not_play": did_not_play,
                }

                row.update(dict(zip(labels, stats)))
                rows.append(row)

    return rows


def extract_plays(data, game_id):
    rows = []

    for play in data.get("plays", []):
        rows.append({
            "game_id": game_id,
            "play_id": play.get("id"),
            "period": play.get("period", {}).get("number"),
            "clock": play.get("clock", {}).get("displayValue"),
            "description": play.get("text"),
            "home_score": play.get("homeScore"),
            "away_score": play.get("awayScore"),
            "scoring_play": play.get("scoringPlay"),
            "type": play.get("type", {}).get("text"),
            "wallclock": play.get("wallclock"),
        })

    return rows


if __name__ == "__main__":

    games = get_games()

    if not games:
        print("No games found.")
        raise SystemExit

    print("\nAVAILABLE GAMES")

    for i, game in enumerate(games):
        print(
            i,
            game["id"],
            game.get("name")
        )

    choice = int(input("\nSelect a game number: "))

    if choice < 0 or choice >= len(games):
        raise ValueError("Invalid game selection.")

    game_id = games[choice]["id"]

    print(f"\nRetrieving game {game_id}...")

    data = get_game_data(game_id)

    from pprint import pprint

    players = extract_players(data, game_id)
    plays = extract_plays(data, game_id)

    players_df = pd.DataFrame(players)
    plays_df = pd.DataFrame(plays)

    print("\nPLAYER STATISTICS")
    print(players_df.to_string(index=False))

    print("\nPLAY-BY-PLAY")
    print(plays_df.head(15).to_string(index=False))

    players_df.to_csv(BASE_DIR/"player_stats.csv", index=False)
    plays_df.to_csv(BASE_DIR/"play_by_play.csv", index=False)

    print("\nSaved:")
    print("player_stats.csv")
    print("play_by_play.csv")
