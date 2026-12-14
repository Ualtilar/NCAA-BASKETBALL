from database.db import connect

conn = connect()

print("PLAYER_GAME_STATS SCHEMA")
for row in conn.execute("PRAGMA table_info(player_game_stats)"):
    print(row)

print("\nPLAYER_GAME_STATS INDEXES")
for row in conn.execute("PRAGMA index_list(player_game_stats)"):
    print(row)

print("\nFOREIGN KEYS")
for row in conn.execute("PRAGMA foreign_key_list(player_game_stats)"):
    print(row)

print("\nEXISTING NULL PLAYER IDS")
result = conn.execute("""
    SELECT COUNT(*)
    FROM player_game_stats
    WHERE player_id IS NULL
""").fetchone()

print("NULL player IDs:", result[0])

conn.close()
