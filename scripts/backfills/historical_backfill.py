
import json
import time
import sqlite3
from datetime import date, timedelta
from pathlib import Path

from collectors.game_data import get_games, get_game_data
from database.db import connect_historical, create_tables
from live_collector import save_game, get_game_status


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[2]
D1_FILE = BASE_DIR / "data" / "division_one_teams.json"

REQUEST_DELAY = 0.5
MAX_RETRIES = 3

SEASONS = [
    (date(2021, 11, 1), date(2022, 4, 10)),
    (date(2022, 11, 1), date(2023, 4, 10)),
    (date(2023, 11, 1), date(2024, 4, 10)),
    (date(2024, 11, 1), date(2025, 4, 10)),
    (date(2025, 11, 1), date(2026, 4, 10)),
    (date(2026, 11, 1), date(2026, 12, 12)),
]


# Start with False for the initial small test.
FULL_BACKFILL = True

TEST_START = date(2021, 11, 1)
TEST_END = date(2021, 11, 3)


# ============================================================
# FILES AND DATABASE
# ============================================================

LOG_DIR = BASE_DIR / "data" / "backfill"
LOG_DIR.mkdir(parents=True, exist_ok=True)

FAILED_FILE = LOG_DIR / "failed_games.json"
UNKNOWN_FILE = LOG_DIR / "unknown_team_ids.json"


def load_json(path, default):
    if not path.exists():
        return default

    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def save_json(path, data):
    temporary = path.with_suffix(".tmp")

    with open(temporary, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2)

    temporary.replace(path)


def load_d1_teams():
    with open(D1_FILE, "r", encoding="utf-8") as file:
        return {str(team_id) for team_id in json.load(file)}


# ============================================================
# GAME FILTERING
# ============================================================

def get_team_ids(game):
    competitors = (
        game.get("competitions", [{}])[0]
        .get("competitors", [])
    )

    return {
        str(team["id"])
        for team in competitors
        if team.get("id") is not None
    }


def is_d1_game(game, d1_teams):
    team_ids = get_team_ids(game)
    return len(team_ids) == 2 and bool(team_ids & d1_teams)


# ============================================================
# COMPLETENESS CHECK
# ============================================================


def game_needs_import(conn, game_id):
    game = conn.execute("""
        SELECT completed
        FROM games
        WHERE game_id = ?
    """, (game_id,)).fetchone()

    if not game or game[0] != 1:
        return True

    players = conn.execute("""
        SELECT COUNT(*)
        FROM player_game_stats
        WHERE game_id = ?
    """, (game_id,)).fetchone()[0]

    unidentified = conn.execute("""
        SELECT COUNT(*)
        FROM unidentified_player_game_records
        WHERE game_id = ?
    """, (game_id,)).fetchone()[0]

    plays = conn.execute("""
        SELECT COUNT(*)
        FROM play_events
        WHERE game_id = ?
    """, (game_id,)).fetchone()[0]

    # Missing player records means the game needs importing.
    if players + unidentified == 0:
        return True

    # Missing play-by-play means the game needs another import.
    if plays == 0:
        return True

    return False


# ============================================================
# FAILURE TRACKING
# ============================================================

def record_failure(failures, game_id, game_date, error):
    previous = failures.get(game_id, {})

    failures[game_id] = {
        "game_date": game_date,
        "error": str(error),
        "attempts": previous.get("attempts", 0) + 1,
    }

    save_json(FAILED_FILE, failures)


# ============================================================
# COLLECT ONE GAME
# ============================================================

def collect_game(conn, game, game_date, failures):
    game_id = str(game["id"])

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            data = get_game_data(game_id)

            save_game(
                conn,
                game,
                data,
                record_snapshots=False
            )

            failures.pop(game_id, None)
            save_json(FAILED_FILE, failures)

            return True

        except Exception as error:
            print(
                f"RETRY {attempt}/{MAX_RETRIES} | "
                f"{game_id} | {error}"
            )

            if attempt == MAX_RETRIES:
                record_failure(
                    failures,
                    game_id,
                    game_date,
                    error
                )
                return False

            time.sleep(2 * attempt)

    return False


# ============================================================
# MAIN COLLECTION
# ============================================================

def main():
    d1_teams = load_d1_teams()
    failures = load_json(FAILED_FILE, {})
    unknown_teams = load_json(UNKNOWN_FILE, {})

    conn = connect_historical()
    create_tables(conn)
    print("\n" + "=" * 60)
    print("BACKFILL DATABASE DIAGNOSTIC")
    print("=" * 60)

    for row in conn.execute("PRAGMA database_list"):
        print("DATABASE:", row[2])

    print("\nGAMES CURRENTLY IN THIS DATABASE:")
    print(conn.execute("SELECT COUNT(*) FROM games").fetchone()[0])

    print("\nPLAYER-GAME RECORDS:")
    print(conn.execute("SELECT COUNT(*) FROM player_game_stats").fetchone()[0])

    print("=" * 60 + "\n")

    total_found = 0
    imported = 0
    skipped = 0
    failed = 0

    if FULL_BACKFILL:
        periods = SEASONS
    else:
        periods = [(TEST_START, TEST_END)]

    print("=" * 65)
    print("NCAA HISTORICAL BACKFILL")
    print("Mode:", "FULL SIX-SEASON" if FULL_BACKFILL else "TEST")
    print("D-I teams loaded:", len(d1_teams))
    print("=" * 65)

    try:
        for season_start, season_end in periods:
            current_date = season_start

            print(
                f"\nSEASON PERIOD: {season_start} to {season_end}"
            )

            while current_date <= season_end:
                date_string = current_date.strftime("%Y%m%d")

                print(f"\nScanning {date_string}")

                try:
                    games = get_games(date_string)

                except Exception as error:
                    failed += 1
                    print(f"SCOREBOARD FAILED | {date_string} | {error}")
                    current_date += timedelta(days=1)
                    time.sleep(REQUEST_DELAY)
                    continue

                eligible = [
                    game for game in games
                    if get_game_status(game) == "post"
                    and is_d1_game(game, d1_teams)
                ]

                print(
                    f"Scoreboard: {len(games)} | "
                    f"Eligible completed D-I games: {len(eligible)}"
                )

                for game in eligible:
                    game_id = str(game["id"])
                    team_ids = get_team_ids(game)

                    total_found += 1

                    for team_id in team_ids - d1_teams:
                        unknown_teams.setdefault(team_id, {
                            "first_seen": date_string,
                            "game_id": game_id,
                        })

                    if not game_needs_import(conn, game_id):
                        skipped += 1
                        continue

                    success = collect_game(
                        conn,
                        game,
                        date_string,
                        failures
                    )

                    if success:
                        imported += 1
                    else:
                        failed += 1

                    time.sleep(REQUEST_DELAY)

                save_json(UNKNOWN_FILE, unknown_teams)

                print(
                    f"Progress | Found: {total_found} | "
                    f"Imported: {imported} | "
                    f"Skipped: {skipped} | Failed: {failed}"
                )

                current_date += timedelta(days=1)

    finally:
        conn.close()

    print("\n" + "=" * 65)
    print("BACKFILL RUN FINISHED")
    print("=" * 65)
    print("Games found:", total_found)
    print("Games imported:", imported)
    print("Games skipped:", skipped)
    print("Failures:", failed)
    print("Remaining failure records:", len(failures))
    print("Unrecognized opponent IDs:", len(unknown_teams))


if __name__ == "__main__":
    main()
