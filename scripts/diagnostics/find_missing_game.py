
from database.db import connect

conn = connect()

rows = conn.execute("""
    SELECT
        g.game_date,
        g.game_id,
        g.status,
        COUNT(DISTINCT p.id) AS player_records,
        COUNT(DISTINCT e.id) AS play_events
    FROM games g
    LEFT JOIN player_game_stats p
        ON g.game_id = p.game_id
    LEFT JOIN play_events e
        ON g.game_id = e.game_id
    GROUP BY g.game_id
    HAVING COUNT(DISTINCT p.id) = 0
        OR COUNT(DISTINCT e.id) = 0
    ORDER BY g.game_date
""").fetchall()

print("GAMES WITH MISSING DATA")
print("=" * 75)

for row in rows:
    print(
        f"Date: {row[0]} | Game: {row[1]} | "
        f"Status: {row[2]} | Player records: {row[3]} | "
        f"Play events: {row[4]}"
    )

print("\nTOTAL AFFECTED GAMES:", len(rows))

conn.close()
