import json
import sqlite3
from pathlib import Path
from urllib.parse import quote

from analytics.archetype_engine.parser import parse_boxscore_record


BASE_DIR = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = BASE_DIR / "data" / "unified_scouting.db"


def connect_readonly(db_path=None):
    """Open the scouting database in strict read-only mode."""
    path = Path(db_path or DEFAULT_DB_PATH).resolve()

    if not path.exists():
        raise FileNotFoundError(f"Database not found: {path}")

    uri = f"file:{quote(path.as_posix(), safe='/:')}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only = ON")
    return conn


def _normalize_source_record(stats):
    """Normalize missing ESPN values without converting them to zero."""
    normalized = dict(stats)

    for key, value in normalized.items():
        if isinstance(value, str) and value.strip() in ("", "-"):
            normalized[key] = None

    return normalized


def iter_player_game_records(
    db_path=None,
    start_date=None,
    end_date=None,
    player_id=None,
    team_ids=None,
):
    """
    Stream parsed player-game records from the database.

    Optional filters:
      start_date: inclusive ISO date/datetime string
      end_date: inclusive ISO date/datetime string
      player_id: exact player ID
      team_ids: iterable of ESPN team IDs

    The database is never modified.
    """
    conn = connect_readonly(db_path)

    try:
        conditions = []
        params = []

        if start_date is not None:
            conditions.append("g.game_date >= ?")
            params.append(start_date)

        if end_date is not None:
            conditions.append("g.game_date <= ?")
            params.append(end_date)

        if player_id is not None:
            conditions.append("pgs.player_id = ?")
            params.append(str(player_id))

        if team_ids is not None:
            team_ids = [str(team_id) for team_id in team_ids]

            if not team_ids:
                return

            placeholders = ",".join("?" for _ in team_ids)
            conditions.append(
                f"pgs.espn_team_id IN ({placeholders})"
            )
            params.extend(team_ids)

        where_clause = (
            "WHERE " + " AND ".join(conditions)
            if conditions else ""
        )

        query = f"""
            SELECT
                pgs.game_id,
                pgs.player_id,
                pgs.team_name,
                pgs.espn_team_id,
                pgs.stats_json,
                p.player_name,
                p.position,
                g.game_date,
                g.status AS game_status,
                g.completed
            FROM player_game_stats pgs
            LEFT JOIN players p
                ON p.player_id = pgs.player_id
            INNER JOIN games g
                ON g.game_id = pgs.game_id
            {where_clause}
            ORDER BY g.game_date, pgs.player_id
        """

        cursor = conn.execute(query, params)

        for row in cursor:
            try:
                source = json.loads(row["stats_json"])
            except (TypeError, json.JSONDecodeError) as exc:
                raise ValueError(
                    "Invalid stats_json for "
                    f"game {row['game_id']}, "
                    f"player {row['player_id']}"
                ) from exc

            if not isinstance(source, dict):
                raise ValueError(
                    "Expected stats_json object for "
                    f"game {row['game_id']}, "
                    f"player {row['player_id']}"
                )

            source = _normalize_source_record(source)
            parsed = parse_boxscore_record(source)

            yield {
                "game_id": row["game_id"],
                "player_id": row["player_id"],
                "player_name": row["player_name"],
                "position": row["position"],
                "team_name": row["team_name"],
                "espn_team_id": row["espn_team_id"],
                "game_date": row["game_date"],
                "game_status": row["game_status"],
                "completed": bool(row["completed"]),
                "parsed": parsed,
            }

    finally:
        conn.close()


def load_player_game_records(player_id, db_path=None):
    """Load one player's complete player-game history."""
    return list(
        iter_player_game_records(
            db_path=db_path,
            player_id=player_id,
        )
    )
from analytics.archetype_engine.feature_engine import aggregate_player_features


def load_player_feature_record(player_id, db_path=None):
    """Load and aggregate one player's available game history."""
    records = load_player_game_records(player_id, db_path=db_path)

    if not records:
        return None

    parsed_games = [
        record["parsed"]
        for record in records
    ]

    features = aggregate_player_features(parsed_games)

    first = records[0]
    latest = records[-1]

    return {
        "player_id": str(player_id),
        "player_name": first["player_name"],
        "position": first["position"],
        "team_name": latest["team_name"],
        "games": records,
        "features": features,
        "first_game_date": first["game_date"],
        "last_game_date": latest["game_date"],
        "games_total": features["games_total"],
        "games_with_performance_data": (
            features["games_with_performance_data"]
        ),
        "quality_counts": features["quality_counts"],
    }
