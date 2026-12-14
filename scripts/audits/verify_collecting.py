
from database.db import connect

conn = connect()

print("DECEMBER 4-5 DATABASE CHECK")
print("=" * 45)

rows = conn.execute("""
    SELECT
        substr(game_date, 1, 10),
        status,
        COUNT(*)
    FROM games
    WHERE game_date >= '2026-12-04'
    GROUP BY substr(game_date, 1, 10), status
    ORDER BY 1, 2
""").fetchall()

for row in rows:
    print(row)

print("\nTOTAL GAMES:")
print(conn.execute(
    "SELECT COUNT(*) FROM games"
).fetchone()[0])

print("\nTOTAL PLAYER-GAME RECORDS:")
print(conn.execute(
    "SELECT COUNT(*) FROM player_game_stats"
).fetchone()[0])

conn.close()
