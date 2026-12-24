
import json
import time
import sqlite3
from datetime import datetime, timezone, timedelta

from collectors.game_data import (
    get_games,
    get_game_data,
    extract_players,
    extract_plays
)

from database.db import connect, create_tables


POLL_INTERVAL = 45


def get_game_status(game):
    return (
        game.get("status", {})
        .get("type", {})
        .get("state", "unknown")
    )


def save_game(conn, game, data, record_snapshots=True):
    game_id = str(game["id"])
    existing = conn.execute(
        "SELECT completed FROM games WHERE game_id = ?",
        (game_id,)
    ).fetchone()

    if existing and existing[0] == 1:
        print(f"Skipping already-completed game {game_id}")
        return
    status = get_game_status(game)
    game_date=game.get("date")

    captured_at = datetime.now(timezone.utc).isoformat()

    players = extract_players(data, game_id)
    plays = extract_plays(data, game_id)

    conn.execute("""
    INSERT INTO games (game_id, status, completed, game_date)
    VALUES (?, ?, ?, ?)
    ON CONFLICT(game_id) DO UPDATE SET
        status = excluded.status,
        completed = excluded.completed,
        game_date = COALESCE(excluded.game_date, games.game_date)
""", (
    game_id,
    status,
    1 if status == "post" else 0,
    game_date
))

    # Save player data.
    for player in players:
        player_id = player.get("player_id")

        team = player.get("team")
        name = player.get("player")
        position = player.get("position")
        espn_team_id = player.get("espn_team_id")
        did_not_play = player.get("did_not_play")

        # Preserve unidentified DNP records separately.
        if not player_id:
            if did_not_play and name:
                team_id_value = (
                    str(espn_team_id)
                    if espn_team_id is not None
                    else None
                )

                existing = conn.execute("""
                    SELECT id
                    FROM unidentified_player_game_records
                    WHERE game_id = ?
                    AND player_name = ?
                    AND (
                        espn_team_id = ?
                        OR (espn_team_id IS NULL AND ? IS NULL)
                    )
                """, (
                    game_id,
                    name,
                    team_id_value,
                    team_id_value
                )).fetchone()

                if existing:
                    conn.execute("""
                        UPDATE unidentified_player_game_records
                        SET team_name = ?,
                            did_not_play = 1,
                            stats_json = ?
                        WHERE id = ?
                    """, (
                        team,
                        json.dumps(player, default=str),
                        existing[0]
                    ))
                else:
                    conn.execute("""
                        INSERT INTO unidentified_player_game_records
                        (game_id, espn_team_id, team_name, player_name,
                         did_not_play, stats_json)
                        VALUES (?, ?, ?, ?, 1, ?)
                    """, (
                        game_id,
                        team_id_value,
                        team,
                        name,
                        json.dumps(player, default=str)
                    ))
            else:
                print(
                    f"DATA ANOMALY | Game {game_id} | "
                    f"Missing player ID | Name: {name} | "
                    f"DNP: {did_not_play}"
                )

            continue

        player_id = str(player_id)

        if team:
            conn.execute(
                "INSERT OR IGNORE INTO teams (team_name) VALUES (?)",
                (team,)
            )

        conn.execute("""
            INSERT INTO players (player_id, player_name, position)
            VALUES (?, ?, ?)
            ON CONFLICT(player_id) DO UPDATE SET
                player_name = COALESCE(excluded.player_name, players.player_name),
                position = COALESCE(excluded.position, players.position)
        """, (player_id, name, position))

        stats_json = json.dumps(player, default=str)

        conn.execute("""
            INSERT INTO player_game_stats
            (game_id, player_id, team_name, espn_team_id, stats_json)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(game_id, player_id) DO UPDATE SET
                team_name = excluded.team_name,
                espn_team_id = excluded.espn_team_id,
                stats_json = excluded.stats_json
        """, (
            game_id,
            player_id,
            team,
            str(espn_team_id) if espn_team_id is not None else None,
            stats_json
        ))

        # Preserve this particular observation in history.
        if record_snapshots:
            conn.execute("""
                INSERT INTO live_snapshots
                (captured_at, game_id, player_id, stats_json)
                VALUES (?, ?, ?, ?)
            """, (captured_at, game_id, player_id, stats_json))

    # Save play-by-play events without duplicating existing events.
    for play in plays:
        play_id = play.get("play_id")

        if play_id is None:
            continue

        conn.execute("""
            INSERT OR IGNORE INTO play_events
            (game_id, play_id, period, clock, description,
             home_score, away_score, scoring_play, event_type,
             wallclock, raw_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            game_id,
            str(play_id),
            play.get("period"),
            play.get("clock"),
            play.get("description"),
            play.get("home_score"),
            play.get("away_score"),
            play.get("scoring_play"),
            play.get("type"),
            play.get("wallclock"),
            json.dumps(play, default=str)
        ))

    conn.commit()

    print(
        f"Game {game_id} | {status.upper()} | "
        f"{len(players)} player rows | {len(plays)} play rows"
    )
    return True

def collect_cycle(conn):
    games = get_games()

    live_count = 0
    final_count = 0

    for game in games:
        game_id = str(game["id"])
        status = get_game_status(game)

        if status not in ("in", "post"):
            continue

        # Only collect a completed game once.
        if status == "post":
            existing = conn.execute(
                "SELECT completed FROM games WHERE game_id = ?",
                (game_id,)
            ).fetchone()

            if existing and existing[0] == 1:
                continue

        try:
            data = get_game_data(game_id)
            saved = save_game(conn, game, data)

            if not saved:
                continue

            if status == "in":
                live_count += 1
            elif status == "post":
                final_count += 1

        except Exception as error:
            try:
                conn.rollback()
            except Exception as rollback_error:
                print(f"Rollback failed for game {game_id}: {rollback_error}")

            print(f"Error collecting game {game_id}: {error}")

    print(
        f"Cycle complete | Active games collected: {live_count} | "
        f"Final games collected: {final_count}"
    )


def reconcile_stale_games(conn):
    """
    Recheck old incomplete games directly through ESPN.
    Only ESPN-confirmed post games are finalized.
    """
    cutoff = datetime.now(timezone.utc) - timedelta(hours=6)

    candidates = conn.execute("""
        SELECT game_id, game_date
        FROM games
        WHERE completed = 0
          AND game_date IS NOT NULL
        ORDER BY game_date ASC
    """).fetchall()

    checked = 0
    recovered = 0

    for game_id, game_date in candidates:
        try:
            parsed_date = datetime.fromisoformat(
                game_date.replace("Z", "+00:00")
            )

            if parsed_date.tzinfo is None:
                parsed_date = parsed_date.replace(tzinfo=timezone.utc)

            if parsed_date > cutoff:
                continue

            checked += 1
            print(f"Reconciling stale game: {game_id}")

            data = get_game_data(str(game_id))

            header = data.get("header", {})
            competitions = header.get("competitions", [])

            if not competitions:
                print(f"  No competition status returned: {game_id}")
                continue

            status = (
                competitions[0]
                .get("status", {})
                .get("type", {})
                .get("state", "unknown")
            )

            if status != "post":
                print(f"  Still unresolved: {game_id} | {status}")
                continue

            game = {
                "id": str(game_id),
                "date": game_date,
                "status": {
                    "type": {
                        "state": "post"
                    }
                }
            }

            saved = save_game(conn, game, data)

            if saved:
                recovered += 1

        except Exception as error:
            print(f"  Reconciliation failed for {game_id}: {error}")

    print(
        f"Reconciliation complete | "
        f"Checked: {checked} | Recovered: {recovered}"
    )


def main():
    conn = connect()
    create_tables(conn)
    cycle_count = 0

    print("=" * 55)
    print("NCAA BASKETBALL LIVE SCOUTING COLLECTOR")
    print(f"Polling every {POLL_INTERVAL} seconds")
    print("Press CTRL+C to stop.")
    print("=" * 55)

    try:
        while True:
            print(
                f"\nChecking scoreboard: "
                f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            )

            try:
                collect_cycle(conn)
                cycle_count+=1

                if cycle_count %10 == 0:
                    reconcile_stale_games(conn)
            except Exception as error:
                print(f"Scoreboard collection error: {error}")

            print(f"Next check in {POLL_INTERVAL} seconds.")
            time.sleep(POLL_INTERVAL)

    except KeyboardInterrupt:
        print("\nCollector stopped.")

    finally:
        conn.close()


if __name__ == "__main__":
    main()
