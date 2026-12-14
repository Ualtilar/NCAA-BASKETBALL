import sqlite3
import json

conn = sqlite3.connect("data/scouting.db")
conn.row_factory = sqlite3.Row

print("\n--- DATABASE TABLES ---")

tables = conn.execute("""
    SELECT name FROM sqlite_master
    WHERE type='table'
""").fetchall()

for table in tables:
    print("\nTABLE:", table["name"])

    columns = conn.execute(
        f"PRAGMA table_info({table['name']})"
    ).fetchall()

    for column in columns:
        print(column["name"], "|", column["type"])

print("\n--- SAMPLE PLAYER STATISTICS ---")

rows = conn.execute("""
    SELECT *
    FROM player_game_stats
    LIMIT 3
""").fetchall()

for row in rows:
    print(dict(row))

print("\n--- SAMPLE PLAYER RECORDS ---")

players = conn.execute("""
    SELECT * FROM players LIMIT 5
""").fetchall()

for player in players:
    print(dict(player))

conn.close()
