from database.db import connect

GAME_IDS = [
    "401365239",  # Central Connecticut vs Quinnipiac
    # Add the other three game IDs from your anomaly audit.
]

conn = connect()

for game_id in GAME_IDS:
    print(f"\nGAME: {game_id}")

    game = conn.execute("""
        SELECT game_id, status, completed, game_date
        FROM games
        WHERE game_id = ?
    """, (game_id,)).fetchone()

    print("Game record:", game)

    count = conn.execute("""
        SELECT COUNT(*)
        FROM player_game_stats
        WHERE game_id = ?
    """, (game_id,)).fetchone()[0]

    print("Stored player records:", count)

conn.close()
