from database.db import connect, create_tables
from collectors.game_data import get_games
from live_collector import save_game
from collectors.game_data import get_game_data

conn = connect()
create_tables(conn)

games = get_games()

# Select one game that is already completed.
game = next(
    (
        g for g in games
        if g.get("status", {}).get("type", {}).get("state") == "post"
    ),
    None
)

if game is None:
    print("No completed games found on scoreboard.")
else:
    game_id = str(game["id"])
    print("Testing game:", game_id)
    print("ESPN date:", game.get("date"))

    data = get_game_data(game_id)

    # Avoid creating unnecessary live snapshots.
    save_game(conn, game, data, record_snapshots=False)

    result = conn.execute("""
        SELECT game_id, game_date, status, completed
        FROM games
        WHERE game_id = ?
    """, (game_id,)).fetchone()

    print("\nDATABASE RESULT:")
    print(tuple(result))

conn.close()
