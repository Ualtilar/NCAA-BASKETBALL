from database.db import connect

conn = connect()

print("DATABASE TABLES")
print("=" * 50)

tables = conn.execute("""
    SELECT name
    FROM sqlite_master
    WHERE type = 'table'
    ORDER BY name
""").fetchall()

for (table,) in tables:
    print(f"\nTABLE: {table}")

    columns = conn.execute(
        f"PRAGMA table_info({table})"
    ).fetchall()

    for column in columns:
        print(column)

conn.close()
