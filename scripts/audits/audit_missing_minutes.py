
import sqlite3
import json
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[2] / "data" / "scouting.db"


def main():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    rows = conn.execute("""
        SELECT
            pgs.game_id,
            pgs.player_id,
            pgs.team_name,
            pgs.espn_team_id,
            pgs.stats_json,
            p.player_name
        FROM player_game_stats pgs
        LEFT JOIN players p
            ON p.player_id = pgs.player_id
        WHERE json_valid(pgs.stats_json) = 1
    """).fetchall()

    missing = []
    for row in rows:
        stats = json.loads(row["stats_json"])

        if stats.get("did_not_play") is not False:
            continue

        if stats.get("MIN") is not None:
            continue

        production = {
            key: stats.get(key)
            for key in ["PTS", "REB", "AST", "STL", "BLK",
                        "FG", "3PT", "FT"]
        }

        has_production = any(
            str(value).strip() not in ("", "0", "0-0", "None")
            for value in production.values()
            if value is not None
        )

        missing.append({
            "player": row["player_name"] or stats.get("player"),
            "player_id": row["player_id"],
            "game_id": row["game_id"],
            "team": row["team_name"],
            "production": production,
            "has_production": has_production
        })

    with_production = [
        record for record in missing
        if record["has_production"]
    ]

    without_production = [
        record for record in missing
        if not record["has_production"]
    ]

    print("=" * 65)
    print("NON-DNP RECORDS WITH MISSING MINUTES")
    print("=" * 65)

    print(f"Total missing-minute non-DNP records: {len(missing)}")
    print(f"Records with apparent production: {len(with_production)}")
    print(f"Records without apparent production: {len(without_production)}")

    print("\nRECORDS WITH PRODUCTION")
    for record in with_production[:50]:
        print(record)

    print("\nRECORDS WITHOUT PRODUCTION")
    for record in without_production[:20]:
        print(record)

    conn.close()


if __name__ == "__main__":
    main()
