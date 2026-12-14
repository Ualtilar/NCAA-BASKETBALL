
from database.db import connect

conn = connect()

games = conn.execute("""
    SELECT game_id, game_date
    FROM games
    WHERE status = 'post'
    ORDER BY game_date DESC
    LIMIT 10
""").fetchall()

for game_id, game_date in games:

    rows = conn.execute("""
        SELECT captured_at
        FROM live_snapshots
        WHERE game_id = ?
        GROUP BY captured_at
        ORDER BY captured_at
    """, (game_id,)).fetchall()

    times = [row[0] for row in rows]

    gaps = []

    from datetime import datetime

    for i in range(1, len(times)):
        previous = datetime.fromisoformat(times[i - 1])
        current = datetime.fromisoformat(times[i])

        gap = (current - previous).total_seconds()

        if gap > 120:
            gaps.append(round(gap / 60, 1))

    print("\n" + "=" * 60)
    print(f"GAME: {game_id} | {game_date}")
    print(f"Snapshot rounds: {len(times)}")
    print(f"Gaps over 2 minutes: {len(gaps)}")
    print(f"Largest gap: {max(gaps, default=0)} minutes")
    print(f"Gaps (minutes): {gaps[:15]}")

conn.close()
