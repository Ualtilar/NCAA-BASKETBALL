
import json
import sqlite3
from pathlib import Path
from datetime import datetime

from analytics.statistics import get_connection
from collectors.game_data import get_game_data, extract_players


def is_missing(value):
    return value in (None, "", "None")


def main():
    conn = get_connection()

    # Identify records marked as played but containing no minutes.
    rows = conn.execute("""
        SELECT game_id, player_id, stats_json
        FROM player_game_stats
    """).fetchall()

    candidates = []

    for row in rows:
        stats = json.loads(row["stats_json"])

        if (
            stats.get("did_not_play") is False
            and is_missing(stats.get("MIN"))
        ):
            candidates.append({
                "game_id": str(row["game_id"]),
                "player_id": str(row["player_id"]),
                "stats": stats,
            })

    print("CANDIDATE RECORDS:", len(candidates))

    if not candidates:
        print("Nothing to repair.")
        conn.close()
        return

    # Fetch each affected game only once.
    game_ids = sorted({r["game_id"] for r in candidates})
    verified = {}
    failed_games = []

    print("AFFECTED GAMES:", len(game_ids))
    print("\nChecking ESPN source records...")

    for index, game_id in enumerate(game_ids, 1):
        try:
            data = get_game_data(game_id)
            players = extract_players(data, game_id)

            for player in players:
                player_id = player.get("player_id")
                if player_id is not None:
                    verified[(game_id, str(player_id))] = (
                        player.get("did_not_play")
                    )

            print(f"[{index}/{len(game_ids)}] Checked {game_id}")

        except Exception as error:
            failed_games.append((game_id, str(error)))

    # Fail closed if any source game could not be checked.
    if failed_games:
        print("\nREPAIR ABORTED: Some games could not be checked.")
        for game_id, error in failed_games:
            print(game_id, error)
        conn.close()
        return

    confirmed = []
    skipped = []

    for record in candidates:
        key = (record["game_id"], record["player_id"])
        source_status = verified.get(key)

        if source_status is True:
            confirmed.append(record)
        else:
            skipped.append((key, source_status))

    print("\nVERIFICATION RESULTS")
    print("Confirmed ESPN DNP:", len(confirmed))
    print("Skipped / unresolved:", len(skipped))

    if skipped:
        print("\nSkipped records:")
        for (game_id, player_id), status in skipped[:20]:
            print(game_id, player_id, "ESPN status:", repr(status))

    if not confirmed:
        print("\nNothing verified for repair.")
        conn.close()
        return

    print("\nOnly the did_not_play field will be updated.")
    answer = input("Type APPLY to create a backup and repair records: ")

    if answer != "APPLY":
        print("Cancelled. Database unchanged.")
        conn.close()
        return

    # Create a consistent SQLite backup before modifying anything.
    root = Path(__file__).resolve().parent.parent
    backup_path = root / "data" / (
        "scouting_before_dnp_repair_"
        + datetime.now().strftime("%Y%m%d_%H%M%S")
        + ".db"
    )

    backup_conn = sqlite3.connect(str(backup_path))
    conn.backup(backup_conn)
    backup_conn.close()

    print("\nBackup created:", backup_path)

    try:
        updated = 0

        for record in confirmed:
            stats = record["stats"].copy()
            stats["did_not_play"] = True

            conn.execute("""
                UPDATE player_game_stats
                SET stats_json = ?
                WHERE game_id = ? AND player_id = ?
            """, (
                json.dumps(stats, default=str),
                record["game_id"],
                record["player_id"],
            ))

            updated += 1

        conn.commit()
        print("\nREPAIR COMPLETE")
        print("Updated records:", updated)

    except Exception:
        conn.rollback()
        print("\nERROR: Changes rolled back.")
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    main()
