from database.db import connect, create_tables

conn = connect()

create_tables(conn)

print("TABLE EXISTS:")
print(
    conn.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        AND name = 'unidentified_player_game_records'
    """).fetchone()
)

print("\nTABLE SCHEMA:")
for row in conn.execute(
    "PRAGMA table_info(unidentified_player_game_records)"
):
    print(row)

print("\nUNIQUE INDEXES:")
for row in conn.execute(
    "PRAGMA index_list(unidentified_player_game_records)"
):
    print(row)

conn.close()
