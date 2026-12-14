import sqlite3
from analytics.statistics import DB_PATH

conn = sqlite3.connect(DB_PATH)

print("PLAYER IDs MATCHING GAME RECORDS:")

print(conn.execute("""
    SELECT COUNT(*)
    FROM players p
    WHERE p.player_id IN (
        SELECT DISTINCT player_id
        FROM player_game_stats
    )
""").fetchone()[0])

print("\nSAMPLE MATCHING PLAYERS:")

rows = conn.execute("""
    SELECT p.player_id, p.player_name,
           COUNT(pgs.id) AS game_records
    FROM players p
    JOIN player_game_stats pgs
        ON p.player_id = pgs.player_id
    GROUP BY p.player_id, p.player_name
    HAVING COUNT(pgs.id) >= 5
    LIMIT 10
""").fetchall()

for row in rows:
    print(row)

conn.close()
