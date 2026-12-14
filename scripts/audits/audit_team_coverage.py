import sqlite3

conn = sqlite3.connect("data/historical_scouting.db")

queries = {
    "Distinct team IDs": """
        SELECT COUNT(DISTINCT espn_team_id)
        FROM player_game_stats
        WHERE espn_team_id IS NOT NULL AND espn_team_id != ''
    """,
    "Matched to registry": """
        SELECT COUNT(DISTINCT p.espn_team_id)
        FROM player_game_stats p
        JOIN teams t ON CAST(p.espn_team_id AS INTEGER) = t.team_id
        WHERE p.espn_team_id IS NOT NULL AND p.espn_team_id != ''
    """,
    "Unmatched team IDs": """
        SELECT COUNT(DISTINCT p.espn_team_id)
        FROM player_game_stats p
        LEFT JOIN teams t ON CAST(p.espn_team_id AS INTEGER) = t.team_id
        WHERE p.espn_team_id IS NOT NULL
          AND p.espn_team_id != ''
          AND t.team_id IS NULL
    """,
    "Missing team IDs": """
        SELECT COUNT(*)
        FROM player_game_stats
        WHERE espn_team_id IS NULL OR espn_team_id = ''
    """,
    "Unidentified player records": """
        SELECT COUNT(*) FROM unidentified_player_game_records
    """,
    "Games with unidentified records": """
        SELECT COUNT(DISTINCT game_id)
        FROM unidentified_player_game_records
    """,
}

print("HISTORICAL TEAM COVERAGE AUDIT")
print("=" * 45)

for label, query in queries.items():
    print(f"{label}: {conn.execute(query).fetchone()[0]}")

print("\nTOP UNMATCHED TEAM IDs")
query = """
    SELECT p.espn_team_id, p.team_name, COUNT(*) AS records
    FROM player_game_stats p
    LEFT JOIN teams t ON CAST(p.espn_team_id AS INTEGER) = t.team_id
    WHERE p.espn_team_id IS NOT NULL
      AND p.espn_team_id != ''
      AND t.team_id IS NULL
    GROUP BY p.espn_team_id, p.team_name
    ORDER BY records DESC
    LIMIT 30
"""

for row in conn.execute(query):
    print(row)

conn.close()
