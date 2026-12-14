
from database.db import connect, create_tables
from collectors.game_data import get_game_data
import time

conn = connect()
create_tables(conn)

game_ids = [
    row[0]
    for row in conn.execute("""
        SELECT game_id
        FROM games
        WHERE game_date IS NULL
    """).fetchall()
]

print("GAMES NEEDING DATES:", len(game_ids))
print("=" * 50)

updated = 0
failed = 0

for index, game_id in enumerate(game_ids, start=1):
    try:
        data = get_game_data(game_id)

        competitions = (
            data.get("header", {})
            .get("competitions", [])
        )

        game_date = (
            competitions[0].get("date")
            if competitions else None
        )

        if game_date:
            conn.execute("""
                UPDATE games
                SET game_date = ?
                WHERE game_id = ?
            """, (game_date, game_id))

            conn.commit()
            updated += 1
            print(f"[{index}/{len(game_ids)}] {game_id} | {game_date}")
        else:
            failed += 1
            print(f"[{index}/{len(game_ids)}] {game_id} | DATE NOT FOUND")

    except Exception as error:
        failed += 1
        print(f"[{index}/{len(game_ids)}] {game_id} | ERROR: {error}")

    time.sleep(0.3)

print("\nBACKFILL COMPLETE")
print("=" * 50)
print("Updated:", updated)
print("Failed:", failed)

remaining = conn.execute("""
    SELECT COUNT(*)
    FROM games
    WHERE game_date IS NULL
""").fetchone()[0]

print("Still missing dates:", remaining)

conn.close()
