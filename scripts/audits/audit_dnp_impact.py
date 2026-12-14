
import sqlite3
import json
from pathlib import Path
from collections import defaultdict

DB_PATH = Path(__file__).resolve().parents[2] / "data" / "scouting.db"


def parse_record(raw):
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else None
    except (json.JSONDecodeError, TypeError):
        return None


def number(value):
    try:
        return float(value) if value is not None else None
    except (ValueError, TypeError):
        return None


def main():
    if not DB_PATH.exists():
        print(f"Database not found: {DB_PATH}")
        return

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    rows = conn.execute("""
        SELECT game_id, player_id, team_name,
               espn_team_id, stats_json
        FROM player_game_stats
    """).fetchall()

    totals = defaultdict(int)
    players = defaultdict(lambda: {
        "name": "",
        "games": 0,
        "dnp": 0,
        "played": 0,
        "missing_minutes": 0,
        "suspicious": 0
    })

    suspicious = []
    invalid_json = 0
    missing_dnp_status = 0
    missing_minutes = 0
    confirmed_dnp = 0
    played = 0

    for row in rows:
        stats = parse_record(row["stats_json"])

        if stats is None:
            invalid_json += 1
            continue

        player_id = row["player_id"]
        player = players[player_id]

        player["name"] = stats.get("player", "Unknown")
        player["games"] += 1

        dnp = stats.get("did_not_play")
        minutes = number(stats.get("MIN"))

        if dnp is None:
            missing_dnp_status += 1

        is_dnp = dnp is True

        if is_dnp:
            confirmed_dnp += 1
            player["dnp"] += 1
            totals["dnp"] += 1
        else:
            player["played"] += 1
            played += 1
            totals["played"] += 1

        if minutes is None:
            missing_minutes += 1
            player["missing_minutes"] += 1
            totals["missing_minutes"] += 1

        stat_values = [
            number(stats.get(key))
            for key in ["PTS", "REB", "AST", "STL", "BLK"]
        ]

        has_production = any(
            value is not None and value != 0
            for value in stat_values
        )

        if is_dnp and (
            (minutes is not None and minutes > 0)
            or has_production
        ):
            player["suspicious"] += 1
            suspicious.append({
                "player": player["name"],
                "player_id": player_id,
                "game_id": row["game_id"],
                "minutes": stats.get("MIN"),
                "points": stats.get("PTS"),
                "rebounds": stats.get("REB"),
                "assists": stats.get("AST")
            })

    print("\n" + "=" * 65)
    print("DNP IMPACT AUDIT")
    print("=" * 65)

    print(f"Total database records: {len(rows):,}")
    print(f"Invalid JSON records: {invalid_json:,}")
    print(f"Confirmed DNPs: {confirmed_dnp:,}")
    print(f"Non-DNP records: {played:,}")
    print(f"Missing DNP status: {missing_dnp_status:,}")
    print(f"Missing minutes: {missing_minutes:,}")

    print("\n1. DNP RECORDS WITH ACTUAL PRODUCTION")
    print(f"Suspicious records: {len(suspicious):,}")

    for record in suspicious[:25]:
        print(record)

    print("\n2. PLAYERS MOST AFFECTED")

    affected = sorted(
        players.items(),
        key=lambda item: item[1]["dnp"],
        reverse=True
    )

    for player_id, data in affected[:25]:
        if data["dnp"] == 0:
            continue

        print({
            "player": data["name"],
            "player_id": player_id,
            "games": data["games"],
            "dnp": data["dnp"],
            "played": data["played"],
            "missing_minutes": data["missing_minutes"],
            "suspicious": data["suspicious"]
        })

    print("\n3. DNP EXCLUSION CHECK")
    print(f"All records: {len(rows):,}")
    print(f"Records excluding confirmed DNPs: "
          f"{len(rows) - confirmed_dnp:,}")

    print("\nAUDIT COMPLETE")
    print("=" * 65)

    conn.close()


if __name__ == "__main__":
    main()
