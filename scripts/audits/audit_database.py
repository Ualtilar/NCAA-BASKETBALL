
import sqlite3

conn = sqlite3.connect("data/scouting.db")

print("\n========== DATABASE AUDIT ==========\n")

tables = [
    "players",
    "games",
    "player_game_stats",
    "play_events",
    "live_snapshots"
]

for table in tables:
    count = conn.execute(
        f"SELECT COUNT(*) FROM {table}"
    ).fetchone()[0]

    print(f"{table}: {count}")

print("\n========== PLAYER COVERAGE ==========\n")

total_players = conn.execute(
    "SELECT COUNT(*) FROM players"
).fetchone()[0]

players_with_stats = conn.execute("""
    SELECT COUNT(DISTINCT player_id)
    FROM player_game_stats
""").fetchone()[0]

players_without_stats = total_players - players_with_stats

print("Total players:", total_players)
print("Players with game records:", players_with_stats)
print("Players without game records:", players_without_stats)

print("\n========== GAME STATUS ==========\n")

for row in conn.execute("""
    SELECT status, completed, COUNT(*)
    FROM games
    GROUP BY status, completed
"""):
    print(row)

print("\n========== PLAYER GAME COVERAGE ==========\n")

for row in conn.execute("""
    SELECT player_id, COUNT(DISTINCT game_id) AS games
    FROM player_game_stats
    GROUP BY player_id
    ORDER BY games DESC
    LIMIT 15
"""):
    print(row)

conn.close()
