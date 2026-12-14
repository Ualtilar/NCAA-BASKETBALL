from database.db import connect, create_tables

conn = connect()
create_tables(conn)

columns = conn.execute(
    "PRAGMA table_info(games)"
).fetchall()

print("GAMES TABLE COLUMNS")
for column in columns:
    print(column[1])

print("\nEXISTING GAME COUNT:")
print(
    conn.execute("SELECT COUNT(*) FROM games").fetchone()[0]
)

conn.close()
