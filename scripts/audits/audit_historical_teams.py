
import json
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

from collectors.game_data import get_games


BASE_DIR = Path(__file__).resolve().parent

D1_FILE = BASE_DIR / "data" / "division_one_teams.json"
OUTPUT_FILE = BASE_DIR / "data" / "historical_team_audit.json"

SEASONS = {
    "2021-22": (date(2021, 11, 1), date(2022, 4, 10)),
    "2022-23": (date(2022, 11, 1), date(2023, 4, 10)),
    "2023-24": (date(2023, 11, 1), date(2024, 4, 10)),
    "2024-25": (date(2024, 11, 1), date(2025, 4, 10)),
    "2025-26": (date(2025, 11, 1), date(2026, 4, 10)),
    "2026-27": (date(2026, 11, 1), date.today()),
}

REQUEST_DELAY = 0.15


def load_current_d1_ids():
    with open(D1_FILE, "r", encoding="utf-8") as file:
        return {str(team_id) for team_id in json.load(file)}


def main():
    current_d1_ids = load_current_d1_ids()

    discovered = defaultdict(set)
    games_scanned = defaultdict(int)
    failed_dates = defaultdict(list)

    print("=" * 65)
    print("HISTORICAL ESPN TEAM DISCOVERY AUDIT")
    print("=" * 65)

    for season, (start_date, end_date) in SEASONS.items():
        print(f"\nScanning {season}")

        current_date = start_date

        while current_date <= end_date:
            date_string = current_date.strftime("%Y%m%d")

            try:
                games = get_games(date_string)

                for game in games:
                    competitions = game.get("competitions", [])
                    if not competitions:
                        continue

                    competitors = competitions[0].get(
                        "competitors", []
                    )

                    for competitor in competitors:
                        team = competitor.get("team", {})
                        team_id = team.get("id")

                        if team_id is None:
                            continue

                        team_id = str(team_id)
                        team_name = team.get("displayName", "Unknown")

                        discovered[season].add(
                            (team_id, team_name)
                        )

                games_scanned[season] += len(games)

            except Exception as error:
                failed_dates[season].append({
                    "date": date_string,
                    "error": str(error)
                })

            current_date += timedelta(days=1)
            time.sleep(REQUEST_DELAY)

        print(
            f"Scoreboard events: {games_scanned[season]} | "
            f"Unique teams: {len(discovered[season])} | "
            f"Failed dates: {len(failed_dates[season])}"
        )

    output = {
        "current_registry_size": len(current_d1_ids),
        "seasons": {}
    }

    for season in SEASONS:
        teams = sorted(
            discovered[season],
            key=lambda item: item[1].lower()
        )

        missing = [
            {"team_id": team_id, "team_name": name}
            for team_id, name in teams
            if team_id not in current_d1_ids
        ]

        output["seasons"][season] = {
            "games_scanned": games_scanned[season],
            "unique_teams": len(teams),
            "teams_missing_from_current_registry": missing,
            "failed_dates": failed_dates[season]
        }

        print(f"\n{season}")
        print("Teams absent from current registry:", len(missing))

        for team in missing:
            print(
                team["team_name"],
                "| ESPN ID:",
                team["team_id"]
            )

    OUTPUT_FILE.parent.mkdir(exist_ok=True)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(output, file, indent=4)

    print("\n" + "=" * 65)
    print("AUDIT FINISHED")
    print("Output:", OUTPUT_FILE)
    print("=" * 65)


if __name__ == "__main__":
    import time
    main()
