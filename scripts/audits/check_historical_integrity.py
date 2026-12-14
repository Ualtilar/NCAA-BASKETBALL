
from database.db import connect

conn = connect()

rows = conn.execute("""
    SELECT
        g.game_date,
        COUNT(DISTINCT g.game_id) AS games,
        COUNT(DISTINCT p.game_id) AS games_with_stats,
        COUNT(DISTINCT e.game_id) AS games_with_plays,
        COUNT(DISTINCT p.id) AS player_records,
        COUNT(DISTINCT e.id) AS play_events
    FROM games g
    LEFT JOIN player_game_stats p
        ON g.game_id = p.game_id
    LEFT JOIN play_events e
        ON g.game_id = e.game_id
    GROUP BY g.game_date
    ORDER BY g.game_date
""").fetchall()

print("HISTORICAL DATA INTEGRITY")
print("=" * 85)

for row in rows:
    print(
        f"{row[0]} | Games: {row[1]} | "
        f"With stats: {row[2]} | With plays: {row[3]} | "
        f"Player records: {row[4]} | Plays: {row[5]}"
    )

conn.close()
