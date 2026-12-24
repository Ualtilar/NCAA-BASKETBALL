
import sqlite3
from pathlib import Path

from mcp.server.fastmcp import FastMCP

DB_PATH = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "unified_scouting.db"
)

mcp = FastMCP("NCAA Scouting Database")

MAX_ROWS = 200


def get_connection():
    if not DB_PATH.is_file():
        raise FileNotFoundError(f"Database not found: {DB_PATH}")

    conn = sqlite3.connect(
        f"{DB_PATH.as_uri()}?mode=ro",
        uri=True,
        timeout=30,
    )
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only = ON")
    return conn


@mcp.tool()
def database_overview() -> str:
    """Show database tables, columns, and approximate record counts."""

    with get_connection() as conn:
        tables = conn.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name NOT LIKE 'sqlite_%'
            ORDER BY name
        """).fetchall()

        output = []

        for item in tables:
            table = item["name"]
            safe_table = '"' + table.replace('"', '""') + '"'

            columns = conn.execute(
                f"PRAGMA table_info({safe_table})"
            ).fetchall()

            count = conn.execute(
                f"SELECT COUNT(*) FROM {safe_table}"
            ).fetchone()[0]

            output.append(
                f"TABLE: {table}\n"
                f"ROWS: {count:,}\n"
                f"COLUMNS: {', '.join(c['name'] for c in columns)}"
            )

        return "\n\n".join(output)


@mcp.tool()
def search_players(name: str) -> str:
    """Search player names in the players table."""

    if not name.strip():
        return "Please provide a player name."

    with get_connection() as conn:
        tables = {
            row["name"]
            for row in conn.execute("""
                SELECT name FROM sqlite_master
                WHERE type = 'table'
            """)
        }

        if "players" not in tables:
            return "No players table found. Check database_overview."

        columns = {
            row["name"]
            for row in conn.execute(
                'PRAGMA table_info("players")'
            )
        }

        name_column = next(
            (c for c in ("name", "player_name", "full_name") if c in columns),
            None,
        )

        if not name_column:
            return "Could not identify the player name column."

        query = (
            f'SELECT * FROM "players" '
            f'WHERE "{name_column}" LIKE ? LIMIT 50'
        )

        rows = conn.execute(query, (f"%{name.strip()}%",)).fetchall()

        if not rows:
            return "No matching players found."

        return "\n".join(str(dict(row)) for row in rows)


@mcp.tool()
def read_query(sql: str) -> str:
    """
    Execute one read-only SQL query.
    Only SELECT and WITH queries are accepted.
    Results are limited to 200 rows.
    """

    statement = sql.strip()

    if not statement:
        return "SQL query cannot be empty."

    if ";" in statement.rstrip(";"):
        return "Only one SQL statement is allowed."

    first_word = statement.split(None, 1)[0].upper()

    if first_word not in ("SELECT", "WITH"):
        return "Only SELECT and WITH queries are allowed."

    if first_word == "WITH" and not statement.upper().lstrip().startswith("WITH"):
        return "Invalid query."

    try:
        with get_connection() as conn:
            cursor = conn.execute(statement)
            rows = cursor.fetchmany(MAX_ROWS + 1)

            if not rows:
                return "Query returned no results."

            truncated = len(rows) > MAX_ROWS
            rows = rows[:MAX_ROWS]

            result = "\n".join(
                str(dict(row)) for row in rows
            )

            if truncated:
                result += f"\n\nResults truncated to {MAX_ROWS} rows."

            return result

    except sqlite3.Error as exc:
        return f"SQLite error: {exc}"


if __name__ == "__main__":
    mcp.run()
