
import json
from collections import defaultdict
from database.db import connect

conn = connect()

games = conn.execute("""
    SELECT game_id, game_date
    FROM games
    WHERE status = 'post'
    ORDER BY game_date DESC
""").fetchall()

print("=" * 85)
print("FINAL BOXSCORE RELIABILITY AUDIT")
print("=" * 85)

issues = 0

for game_id, game_date in games:

    rows = conn.execute("""
        SELECT team_name, stats_json
        FROM player_game_stats
        WHERE game_id = ?
    """, (game_id,)).fetchall()

    teams = defaultdict(lambda: {
        "players": 0,
        "played": 0,
        "dnp": 0,
        "points": 0,
        "minutes": 0,
        "scoring_errors": 0
    })

    for team_name, stats_json in rows:
        try:
            stats = json.loads(stats_json)
        except (json.JSONDecodeError, TypeError):
            issues += 1
            continue

        team = teams[team_name]
        team["players"] += 1

        if stats.get("did_not_play"):
            team["dnp"] += 1
            continue

        team["played"] += 1

        try:
            points = int(stats.get("PTS", 0))
            team["points"] += points

            minutes = stats.get("MIN", "0")
            team["minutes"] += float(minutes)

            fgm = int(stats["FG"].split("-")[0])
            three_pm = int(stats["3PT"].split("-")[0])
            ftm = int(stats["FT"].split("-")[0])

            calculated_points = 2 * fgm + three_pm + ftm

            if calculated_points != points:
                team["scoring_errors"] += 1

        except (ValueError, KeyError, AttributeError):
            team["scoring_errors"] += 1

    game_issues = sum(
        team["scoring_errors"] for team in teams.values()
    )

    issues += game_issues

    print(f"\nGAME: {game_id} | {game_date}")

    for team_name, team in teams.items():
        print(
            f"{team_name}: "
            f"Players={team['players']} | "
            f"Played={team['played']} | "
            f"DNP={team['dnp']} | "
            f"Points={team['points']} | "
            f"Minutes={team['minutes']:.0f} | "
            f"Scoring errors={team['scoring_errors']}"
        )

print("\n" + "=" * 85)
print("AUDIT SUMMARY")
print("=" * 85)
print("Completed games checked:", len(games))
print("Scoring/stat parsing issues:", issues)

conn.close()
