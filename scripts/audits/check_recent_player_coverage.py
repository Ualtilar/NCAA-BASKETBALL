
from database.db import connect

conn = connect()

rows = conn.execute("""
    SELECT
        COUNT(DISTINCT pgs.player_id),
        COUNT(DISTINCT pgs.game_id),
        COUNT(*)
    FROM player_game_stats pgs
    JOIN games g ON g.game_id = pgs.game_id
    WHERE substr(g.game_date, 1, 10)
        IN ('2026-12-05', '2026-12-06')
""").fetchone()

print("RECENT PLAYER COVERAGE")
print("======================")
print("Unique players with records:", rows[0])
print("Games represented:", rows[1])
print("Player-game records:", rows[2])

# Players with actual playing time
played = conn.execute("""
    SELECT COUNT(DISTINCT pgs.player_id)
    FROM player_game_stats pgs
    JOIN games g ON g.game_id = pgs.game_id
    WHERE substr(g.game_date, 1, 10)
        IN ('2026-12-05', '2026-12-06')
      AND json_valid(pgs.stats_json)
      AND CAST(
          json_extract(pgs.stats_json, '$.MIN')
          AS REAL
      ) > 0
""").fetchone()[0]

print("Players with recorded minutes:", played)

conn.close()
