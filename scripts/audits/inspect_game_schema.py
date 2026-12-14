import sqlite3

conn = sqlite3.connect("data/historical_scouting.db")

for table in ["games", "player_game_stats", "teams"]:
    print(f"\n{'=' * 50}")
    print(table.upper())
    print("=" * 50)

    rows = conn.execute(
        f"PRAGMA table_info({table})"
    ).fetchall()

    for row in rows:
        print(row)

print("\nSAMPLE GAME")
for row in conn.execute("SELECT * FROM games LIMIT 1"):
    print(row)

conn.close()
