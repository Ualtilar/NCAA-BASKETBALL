import json
import sys
import time
from pathlib import Path
from collections import defaultdict

BASE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE_DIR))

from collectors.game_data import get_game_data
from database.db import connect

D1_PATH = BASE_DIR / "data" / "division_one_teams.json"

SAMPLE_SIZE = 50
CUTOFF = "2026-12-13"
REQUEST_DELAY = 0.25


def parse_stat(value):
    try:
        made, attempted = str(value).split("-", 1)
        return int(made), int(attempted)
    except (ValueError, AttributeError):
        return None


def main():
    with open(D1_PATH, encoding="utf-8") as file:
        d1_teams = set(map(str, json.load(file)))

    conn = connect()

    games = conn.execute("""
        SELECT g.game_id, g.game_date
        FROM games g
        JOIN player_game_stats pgs
            ON pgs.game_id = g.game_id
        WHERE g.status = 'post'
          AND g.completed = 1
          AND substr(g.game_date, 1, 10) <= ?
          AND pgs.espn_team_id IN (
              SELECT value FROM json_each(?)
          )
        GROUP BY g.game_id
        HAVING COUNT(DISTINCT pgs.espn_team_id) = 2
        ORDER BY g.game_date DESC
    """, (CUTOFF, json.dumps(sorted(d1_teams)))).fetchall()

    conn.close()

    step = max(1, len(games) // SAMPLE_SIZE)
    selected = games[::step][:SAMPLE_SIZE]

    totals = defaultdict(int)
    discrepancies = []

    print("=" * 80)
    print("STRUCTURED ESPN FG RECONCILIATION")
    print("=" * 80)
    print("Eligible games:", len(games))
    print("Selected games:", len(selected))

    for index, (game_id, game_date) in enumerate(selected, 1):
        print(f"\n[{index}/{len(selected)}] {game_id} | {game_date}")

        try:
            data = get_game_data(str(game_id))
        except Exception as error:
            totals["request_failures"] += 1
            print("REQUEST FAILED:", error)
            continue

        box_players = {}

        for team in (data.get("boxscore") or {}).get("players", []):
            for group in team.get("statistics", []):
                labels = group.get("labels", [])

                for athlete in group.get("athletes", []):
                    player = athlete.get("athlete", {})
                    player_id = str(player.get("id") or "")

                    if not player_id:
                        continue

                    stats = dict(zip(labels, athlete.get("stats", [])))
                    fg = parse_stat(stats.get("FG"))
                    three = parse_stat(stats.get("3PT"))

                    if fg is None:
                        continue

                    box_players[player_id] = {
                        "name": player.get("displayName", player_id),
                        "fgm": fg[0],
                        "fga": fg[1],
                        "three_m": three[0] if three else None,
                        "three_a": three[1] if three else None,
                    }

        pbp = defaultdict(lambda: {
            "fgm": 0,
            "fga": 0,
            "three_m": 0,
            "three_a": 0,
        })

        missing_participants = 0
        unmatched_shooter_ids = 0
        invalid_attempts = 0

        for play in data.get("plays") or []:
            if not play.get("shootingPlay"):
                continue

            points = play.get("pointsAttempted")
            if points == 1:
                continue

            if points in (2, 3):
                # Newer ESPN format
                shot_value = points

            elif points == 0:
                # Older ESPN format
                shot_type = (play.get("type") or {}).get("text", "")
                description = (play.get("text") or "").lower()

                if shot_type == "MadeFreeThrow":
                    continue

                if shot_type in ("LayUpShot", "DunkShot", "TipShot"):
                    shot_value = 2

                elif shot_type == "JumpShot":
                    shot_value = 3 if "three point" in description else 2

                else:
                    invalid_attempts += 1
                    continue

            else:
                invalid_attempts += 1
                continue
            participants = play.get("participants") or []

            if not participants:
                missing_participants += 1
                print(
                    "MISSING PARTICIPANTS:",
                    game_id,
                    play.get("type", {}).get("text"),
                    "| points:", points,
                    "| text:", play.get("text"),
                    "| scoring:", play.get("scoringPlay")
                )
                continue

            shooter_id = str(
                (participants[0].get("athlete") or {}).get("id") or ""
            )

            if not shooter_id or shooter_id not in box_players:
                unmatched_shooter_ids += 1
                continue
            pbp[shooter_id]["fga"] += 1

            if play.get("scoringPlay"):
                pbp[shooter_id]["fgm"] += 1

            if shot_value == 3:
                pbp[shooter_id]["three_a"] += 1
                if play.get("scoringPlay"):
                    pbp[shooter_id]["three_m"] += 1

        game_diffs = 0

        for player_id, box in box_players.items():
            events = pbp[player_id]

            checks = {
                "fgm": box["fgm"] == events["fgm"],
                "fga": box["fga"] == events["fga"],
            }

            totals["player_records"] += 1
            totals["fgm_exact"] += int(checks["fgm"])
            totals["fga_exact"] += int(checks["fga"])
            totals["fully_exact"] += int(all(checks.values()))

            if not all(checks.values()):
                game_diffs += 1
                discrepancies.append({
                    "date": game_date,
                    "game": game_id,
                    "player": box["name"],
                    "box": f'{box["fgm"]}/{box["fga"]}',
                    "pbp": f'{events["fgm"]}/{events["fga"]}',
                    "three_box": (
                        f'{box["three_m"]}/{box["three_a"]}'
                        if box["three_m"] is not None else "N/A"
                    ),
                    "three_pbp": (
                        f'{events["three_m"]}/{events["three_a"]}'
                    ),
                })

        totals["games_processed"] += 1
        totals["games_with_discrepancies"] += int(game_diffs > 0)
        totals["invalid_attempts"] += invalid_attempts
        totals["missing_participants"] += missing_participants
        totals["unmatched_shooter_ids"] += unmatched_shooter_ids

        print("Missing participants:", missing_participants)
        print("Unmatched shooter IDs:", unmatched_shooter_ids)

        time.sleep(REQUEST_DELAY)

    print("\n" + "=" * 80)
    print("FINAL AUDIT")
    print("=" * 80)

    for key, value in totals.items():
        print(f"{key}: {value}")

    records = totals["player_records"]

    if records:
        print(
            "FGM exact rate:",
            f'{100 * totals["fgm_exact"] / records:.2f}%'
        )
        print(
            "FGA exact rate:",
            f'{100 * totals["fga_exact"] / records:.2f}%'
        )
        print(
            "Full FG reconciliation:",
            f'{100 * totals["fully_exact"] / records:.2f}%'
        )

    print("\nFIRST 50 DISCREPANCIES")

    for item in discrepancies[:50]:
        print(
            f'{item["date"]} | {item["game"]} | {item["player"]} | '
            f'BOX {item["box"]} | PBP {item["pbp"]} | '
            f'3PT BOX {item["three_box"]} | '
            f'3PT PBP {item["three_pbp"]}'
        )


if __name__ == "__main__":
    main()
