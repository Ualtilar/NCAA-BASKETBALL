
import json
import time
import os
from datetime import date, timedelta
from pathlib import Path
from collections import Counter

from collectors.game_data import get_games


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

D1_FILE = DATA_DIR / "division_one_teams.json"
MANIFEST_FILE = DATA_DIR / "six_season_game_manifest.json"

REQUEST_DELAY = 0.1

SEASONS = [
    {
        "season": "2021-22",
        "start": date(2021, 11, 1),
        "end": date(2022, 5, 31),
    },
    {
        "season": "2022-23",
        "start": date(2022, 11, 1),
        "end": date(2023, 5, 31),
    },
    {
        "season": "2023-24",
        "start": date(2023, 11, 1),
        "end": date(2024, 5, 31),
    },
    {
        "season": "2024-25",
        "start": date(2024, 11, 1),
        "end": date(2025, 5, 31),
    },
    {
        "season": "2025-26",
        "start": date(2025, 11, 1),
        "end": date(2026, 5, 31),
    },
    {
        "season": "2026-27",
        "start": date(2026, 11, 1),
        "end": date(2026, 12, 7),
    },
]


# ============================================================
# LOAD D1 TEAM REGISTRY
# ============================================================

with open(D1_FILE, "r", encoding="utf-8") as file:
    D1_TEAMS = {str(team_id) for team_id in json.load(file)}

if not D1_TEAMS:
    raise ValueError("D1 team registry is empty.")


# ============================================================
# HELPERS
# ============================================================

def get_competitors(game):
    competitions = game.get("competitions", [])

    if not competitions:
        return []

    return competitions[0].get("competitors", [])


def get_team_information(game):
    competitors = get_competitors(game)

    team_info = []

    for competitor in competitors:
        team = competitor.get("team", {})

        team_info.append({
            "team_id": str(team.get("id", "")),
            "team_name": team.get("displayName") or team.get("name"),
            "home_away": competitor.get("homeAway"),
        })

    return team_info


def get_game_status(game):
    return (
        game.get("status", {})
        .get("type", {})
        .get("state", "unknown")
    )


def get_game_date(game, requested_date):
    return (
        game.get("date")
        or game.get("competitions", [{}])[0].get("date")
        or requested_date
    )


def atomic_write_json(path, data):
    temp_path = path.with_suffix(path.suffix + ".tmp")

    with open(temp_path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)

    os.replace(temp_path, path)


# ============================================================
# MAIN SCANNER
# ============================================================

def main():

    all_games = {}
    global_failed_dates = []
    global_missing_ids = []
    global_duplicate_ids = []

    print("=" * 65)
    print("SIX-SEASON NCAA D1 SCHEDULE AUDIT")
    print("=" * 65)

    for season_config in SEASONS:

        season = season_config["season"]
        current_date = season_config["start"]
        end_date = season_config["end"]

        season_games = {}
        failed_dates = []
        missing_ids = []
        duplicate_ids = []

        total_events = 0
        both_d1 = 0
        one_d1 = 0
        neither_d1 = 0
        completed = 0

        monthly_counts = Counter()

        print(f"\nSTARTING SEASON: {season}")
        print("-" * 65)

        while current_date <= end_date:

            requested_date = current_date.strftime("%Y%m%d")

            try:
                games = get_games(requested_date)

                for game in games:

                    total_events += 1

                    game_id = str(game.get("id", ""))

                    if not game_id:
                        missing_ids.append(requested_date)
                        continue

                    team_info = get_team_information(game)
                    team_ids = {
                        team["team_id"]
                        for team in team_info
                        if team["team_id"]
                    }

                    if len(team_ids) != 2 or len(team_info) != 2:
                        missing_ids.append(game_id)
                        continue

                    d1_count = len(team_ids & D1_TEAMS)

                    if d1_count == 0:
                        neither_d1 += 1
                        continue

                    if d1_count == 2:
                        both_d1 += 1
                    else:
                        one_d1 += 1

                    if get_game_status(game) == "post":
                        completed += 1

                    game_date = get_game_date(game, requested_date)

                    record = {
                        "game_id": game_id,
                        "season": season,
                        "game_date": game_date,
                        "status": get_game_status(game),
                        "home_team_id": None,
                        "home_team_name": None,
                        "away_team_id": None,
                        "away_team_name": None,
                        "d1_team_count": d1_count,
                    }

                    for team in team_info:
                        if team["home_away"] == "home":
                            record["home_team_id"] = team["team_id"]
                            record["home_team_name"] = team["team_name"]

                        elif team["home_away"] == "away":
                            record["away_team_id"] = team["team_id"]
                            record["away_team_name"] = team["team_name"]

                    if game_id in all_games:
                        duplicate_ids.append(game_id)
                        global_duplicate_ids.append(game_id)
                        continue

                    season_games[game_id] = record
                    all_games[game_id] = record

                    monthly_counts[current_date.strftime("%Y-%m")] += 1

            except Exception as error:
                failed_dates.append({
                    "date": requested_date,
                    "error": str(error),
                })

                global_failed_dates.append({
                    "season": season,
                    "date": requested_date,
                    "error": str(error),
                })

            current_date += timedelta(days=1)

            if current_date.day == 1:
                print(
                    f"Scanned through {current_date.strftime('%Y%m%d')} "
                    f"| Eligible games: {len(season_games)}"
                )

            time.sleep(REQUEST_DELAY)

        global_missing_ids.extend(
            {"season": season, "id": item}
            for item in missing_ids
        )

        eligible_count = len(season_games)
        unfinished_games = [
            game for game in season_games.values()
            if game["status"] != "post"
        ]

        print("\nUNFINISHED / NON-POST GAMES")

        for game in unfinished_games:
            print(
                game["game_id"],
                "|",
                game["game_date"],
                "|",
                game["status"],
                "|",
                game["away_team_name"],
                "at",
                game["home_team_name"],
            )

        print("Total unfinished:", len(unfinished_games))

        print(f"\n{season} RESULTS")
        print(f"Scoreboard events: {total_events}")
        print(f"Eligible D1 games: {eligible_count}")
        print(f"Completed eligible games: {completed}")
        print(f"Both teams D1: {both_d1}")
        print(f"One team D1: {one_d1}")
        print(f"Neither team D1: {neither_d1}")
        print(f"Missing team IDs / invalid competitors: {len(missing_ids)}")
        print(f"Duplicate game IDs: {len(duplicate_ids)}")
        print(f"Failed dates: {len(failed_dates)}")

        print("\nMONTHLY COUNTS")

        for month, count in sorted(monthly_counts.items()):
            print(f"{month}: {count}")

        print("-" * 65)

    # ========================================================
    # FINAL VALIDATION
    # ========================================================

    print("\n" + "=" * 65)
    print("SIX-SEASON FINAL RESULTS")
    print("=" * 65)

    for config in SEASONS:
        season = config["season"]
        count = sum(
            1 for game in all_games.values()
            if game["season"] == season
        )
        print(f"{season}: {count} eligible games")

    total_games = len(all_games)

    print(f"\nTOTAL UNIQUE ELIGIBLE GAMES: {total_games}")
    print(f"Failed dates: {len(global_failed_dates)}")
    print(f"Missing / invalid team IDs: {len(global_missing_ids)}")
    print(f"Duplicate game IDs: {len(global_duplicate_ids)}")

    passed = (
        not global_failed_dates
        and not global_missing_ids
        and not global_duplicate_ids
    )

    if passed:

        manifest = {
            "manifest_version": 1,
            "created_at": date.today().isoformat(),
            "d1_team_registry_count": len(D1_TEAMS),
            "total_unique_games": total_games,
            "seasons": [
                {
                    "season": config["season"],
                    "start": config["start"].isoformat(),
                    "end": config["end"].isoformat(),
                }
                for config in SEASONS
            ],
            "games": sorted(
                all_games.values(),
                key=lambda game: (
                    game["game_date"],
                    game["game_id"],
                ),
            ),
        }

        atomic_write_json(MANIFEST_FILE, manifest)

        print("\nRESULT: SIX-SEASON SCHEDULE AUDIT PASSED")
        print(f"Manifest saved to: {MANIFEST_FILE}")

    else:
        print("\nRESULT: AUDIT NOT PASSED")
        print("No final manifest was written.")
        print("Resolve failed dates, missing IDs, or duplicates first.")


if __name__ == "__main__":
    main()
