
import sqlite3

from collectors.game_data import get_game_data
from database.db import create_tables
from live_collector import save_game


GAME_ID = "401365239"

# Use an isolated database. This does NOT modify scouting.db.
conn = sqlite3.connect(":memory:")
create_tables(conn)

data = get_game_data(GAME_ID)

game = {
    "id": GAME_ID,
    "date": "2021-11-09T00:00Z",
    "status": {
        "type": {
            "state": "post"
        }
    }
}

tables = [
    "games",
    "players",
    "player_game_stats",
    "unidentified_player_game_records",
    "play_events",
    "live_snapshots",
]


def print_counts(conn, label):
    print(f"\n{label}")
    for table in tables:
        count = conn.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]
        print(f"{table}: {count}")


try:
    print("=" * 55)
    print("FIRST IMPORT")
    print("=" * 55)

    save_game(conn, game, data, record_snapshots=False)
    print_counts(conn, "AFTER FIRST IMPORT")

    print("\n" + "=" * 55)
    print("SECOND IMPORT")
    print("=" * 55)

    save_game(conn, game, data, record_snapshots=False)
    print_counts(conn, "AFTER SECOND IMPORT")

    print("\nUNIDENTIFIED DNP RECORDS:")
    for row in conn.execute("""
        SELECT player_name, team_name, espn_team_id, did_not_play
        FROM unidentified_player_game_records
        WHERE game_id = ?
    """, (GAME_ID,)):
        print(row)

    print("\nHISTORICAL SNAPSHOTS:")
    print(conn.execute("""
        SELECT COUNT(*)
        FROM live_snapshots
        WHERE game_id = ?
    """, (GAME_ID,)).fetchone()[0])

finally:
    conn.close()
