
import json
import sqlite3
from pathlib import Path


# --------------------------------------------------
# DATABASE
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

from database.db import DB_PATH

D1_TEAMS_PATH = BASE_DIR / "data" / "division_one_teams.json"

with open(D1_TEAMS_PATH, "r", encoding="utf-8") as file:
    D1_TEAM_IDS = {
        str(team_id)
        for team_id in json.load(file)
    }


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def search_players(search_term="", limit=100):
    """Search the player database by name."""

    conn = get_connection()

    try:
        rows = conn.execute("""
            SELECT
                player_id,
                player_name,
                position
            FROM players
            WHERE player_name LIKE ?
            ORDER BY player_name
            LIMIT ?
        """, (f"%{search_term}%", limit)).fetchall()

        return [dict(row) for row in rows]

    finally:
        conn.close()
# --------------------------------------------------
# DATA PARSING
# --------------------------------------------------

def parse_made_attempted(value):
    """Convert '8-15' into (8, 15)."""

    try:
        made, attempted = str(value).split("-")
        return int(made), int(attempted)
    except (ValueError, TypeError):
        return 0, 0


def parse_number(value):
    """Safely convert a statistic into a number."""

    try:
        return float(value)
    except (ValueError, TypeError):
        return 0.0


def parse_minutes(value):
    """Convert minutes such as '17' or '17:32' into decimal minutes."""

    if value is None:
        return 0.0

    value = str(value)

    try:
        if ":" in value:
            minutes, seconds = value.split(":")
            return int(minutes) + int(seconds) / 60

        return float(value)

    except (ValueError, TypeError):
        return 0.0


# --------------------------------------------------
# INDIVIDUAL GAME STATISTICS
# --------------------------------------------------

def calculate_game_metrics(raw_stats):
    """Calculate traditional and advanced metrics for one player-game."""

    fg_m, fg_a = parse_made_attempted(raw_stats.get("FG"))
    three_m, three_a = parse_made_attempted(raw_stats.get("3PT"))
    ft_m, ft_a = parse_made_attempted(raw_stats.get("FT"))

    minutes = parse_minutes(raw_stats.get("MIN"))

    points = parse_number(raw_stats.get("PTS"))
    rebounds = parse_number(raw_stats.get("REB"))
    assists = parse_number(raw_stats.get("AST"))
    turnovers = parse_number(raw_stats.get("TO"))
    steals = parse_number(raw_stats.get("STL"))
    blocks = parse_number(raw_stats.get("BLK"))

    offensive_rebounds = parse_number(raw_stats.get("OREB"))
    defensive_rebounds = parse_number(raw_stats.get("DREB"))
    fouls = parse_number(raw_stats.get("PF"))

    efg = (
        (fg_m + 0.5 * three_m) / fg_a
        if fg_a > 0 else None
    )

    ts = (
        points / (2 * (fg_a + 0.44 * ft_a))
        if (fg_a + 0.44 * ft_a) > 0 else None
    )

    fg_pct = fg_m / fg_a if fg_a > 0 else None
    three_pct = three_m / three_a if three_a > 0 else None
    ft_pct = ft_m / ft_a if ft_a > 0 else None

    ast_to = assists / turnovers if turnovers > 0 else None

    three_point_rate = three_a / fg_a if fg_a > 0 else None
    free_throw_rate = ft_a / fg_a if fg_a > 0 else None

    def per_40(stat):
        return stat * 40 / minutes if minutes > 0 else None

    return {
        "minutes": minutes,
        "points": points,
        "rebounds": rebounds,
        "assists": assists,
        "turnovers": turnovers,
        "steals": steals,
        "blocks": blocks,
        "offensive_rebounds": offensive_rebounds,
        "defensive_rebounds": defensive_rebounds,
        "fouls": fouls,

        "fgm": fg_m,
        "fga": fg_a,
        "three_pm": three_m,
        "three_pa": three_a,
        "ftm": ft_m,
        "fta": ft_a,

        "fg_pct": fg_pct,
        "three_pct": three_pct,
        "ft_pct": ft_pct,
        "efg_pct": efg,
        "ts_pct": ts,
        "ast_to": ast_to,
        "three_point_rate": three_point_rate,
        "free_throw_rate": free_throw_rate,

        "points_per_40": per_40(points),
        "rebounds_per_40": per_40(rebounds),
        "assists_per_40": per_40(assists),
        "steals_per_40": per_40(steals),
        "blocks_per_40": per_40(blocks),
        "turnovers_per_40": per_40(turnovers),
    }


# --------------------------------------------------
# PLAYER GAME LOG
# --------------------------------------------------

def get_player_game_log(player_id, season_start=None, season_end=None):
    """Retrieve only Division I game performances for a player."""

    conn = get_connection()

    placeholders = ",".join("?" for _ in D1_TEAM_IDS)
    date_filter = ""
    date_params = []

    if season_start:
        date_filter += " AND g.game_date >= ?"
        date_params.append(season_start)

    if season_end:
        date_filter += " AND g.game_date < ?"
        date_params.append(season_end)

    try:
        rows = conn.execute(f"""
            SELECT
                pgs.id,
                pgs.game_id,
                pgs.team_name,
                pgs.espn_team_id,
                pgs.stats_json
            FROM player_game_stats AS pgs
            JOIN games AS g
                ON g.game_id = pgs.game_id
            WHERE pgs.player_id = ?
            AND g.completed = 1
            AND CAST(pgs.espn_team_id AS TEXT) IN ({placeholders})
            {date_filter}
            ORDER BY g.game_date ASC, pgs.id ASC
        """, (str(player_id), *sorted(D1_TEAM_IDS), *date_params)).fetchall()

    finally:
        conn.close()

    game_log = []

    for row in rows:
        raw = json.loads(row["stats_json"])
        metrics = calculate_game_metrics(raw)

        game_log.append({
            "game_id": row["game_id"],
            "team": row["team_name"],
            "espn_team_id": row["espn_team_id"],
            "player": raw.get("player"),
            "position": raw.get("position"),
            "did_not_play": raw.get("did_not_play", False),
            **metrics
        })

    return game_log




def iter_player_game_logs(conn, season_start=None, season_end=None):
    """
    Stream completed Division I game logs, grouped by player.
    Optional date boundaries allow season-specific evaluation.
    """

    placeholders = ",".join("?" for _ in D1_TEAM_IDS)

    date_filter = ""
    date_params = []

    if season_start:
        date_filter += " AND g.game_date >= ?"
        date_params.append(season_start)

    if season_end:
        date_filter += " AND g.game_date < ?"
        date_params.append(season_end)

    cursor = conn.execute(f"""
        SELECT
            pgs.player_id,
            pgs.id,
            pgs.game_id,
            pgs.team_name,
            pgs.espn_team_id,
            pgs.stats_json
        FROM player_game_stats AS pgs
        JOIN games AS g
            ON g.game_id = pgs.game_id
        WHERE g.completed = 1
        AND CAST(pgs.espn_team_id AS TEXT) IN ({placeholders})
        {date_filter}
        ORDER BY
            CAST(pgs.player_id AS TEXT),
            g.game_date ASC,
            pgs.id ASC
    """, (*sorted(D1_TEAM_IDS), *date_params))

    current_player_id = None
    game_log = []

    for row in cursor:
        player_id = str(row["player_id"])

        if current_player_id is not None and player_id != current_player_id:
            yield current_player_id, game_log
            game_log = []

        current_player_id = player_id

        raw = json.loads(row["stats_json"])
        metrics = calculate_game_metrics(raw)

        game_log.append({
            "game_id": row["game_id"],
            "team": row["team_name"],
            "espn_team_id": row["espn_team_id"],
            "player": raw.get("player"),
            "position": raw.get("position"),
            "did_not_play": raw.get("did_not_play", False),
            **metrics
        })

    if current_player_id is not None:
        yield current_player_id, game_log

# --------------------------------------------------
# PLAYER AGGREGATE STATISTICS
# --------------------------------------------------

def get_player_season_stats_from_games(games):
    """Calculate aggregate statistics across all recorded games."""

    played_games = [
        game for game in games
        if not game["did_not_play"] and game["minutes"] > 0
    ]

    if not played_games:
        return None
    def get_player_season_stats(player_id):
        """Retrieve and calculate aggregate statistics for a player."""

        games = get_player_game_log(player_id)
        return get_player_season_stats_from_games(games)

    counting_stats = [
        "points", "rebounds", "assists", "turnovers",
        "steals", "blocks", "offensive_rebounds",
        "defensive_rebounds", "fouls",
        "fgm", "fga", "three_pm", "three_pa",
        "ftm", "fta"
    ]

    totals = {
        stat: sum(game[stat] for game in played_games)
        for stat in counting_stats
    }

    gp = len(played_games)
    total_minutes = sum(game["minutes"] for game in played_games)

    def average(stat):
        return totals[stat] / gp

    def percentage(made, attempted):
        return totals[made] / totals[attempted] if totals[attempted] else None

    fg_pct = percentage("fgm", "fga")
    three_pct = percentage("three_pm", "three_pa")
    ft_pct = percentage("ftm", "fta")

    efg_pct = (
        (totals["fgm"] + 0.5 * totals["three_pm"]) / totals["fga"]
        if totals["fga"] else None
    )

    ts_denominator = 2 * (
        totals["fga"] + 0.44 * totals["fta"]
    )

    ts_pct = (
        totals["points"] / ts_denominator
        if ts_denominator else None
    )

    ast_to = (
        totals["assists"] / totals["turnovers"]
        if totals["turnovers"] else None
    )

    def per_40(stat):
        return (
            totals[stat] * 40 / total_minutes
            if total_minutes > 0 else None
        )


    return {
        "games_played": gp,
        "games_recorded": len(games),
        "total_minutes": total_minutes,
        "minutes_per_game": total_minutes / gp,

        **totals,

        "ppg": average("points"),
        "rpg": average("rebounds"),
        "apg": average("assists"),
        "tov_per_game": average("turnovers"),
        "spg": average("steals"),
        "bpg": average("blocks"),

        "fg_pct": fg_pct,
        "three_pct": three_pct,
        "ft_pct": ft_pct,
        "efg_pct": efg_pct,
        "ts_pct": ts_pct,
        "ast_to": ast_to,

        "three_point_rate": (
            totals["three_pa"] / totals["fga"]
            if totals["fga"] else None
        ),

        "free_throw_rate": (
            totals["fta"] / totals["fga"]
            if totals["fga"] else None
        ),

        "points_per_40": per_40("points"),
        "rebounds_per_40": per_40("rebounds"),
        "assists_per_40": per_40("assists"),
        "steals_per_40": per_40("steals"),
        "blocks_per_40": per_40("blocks"),
        "turnovers_per_40": per_40("turnovers"),
    }

def get_player_season_stats(player_id):
    """Retrieve and calculate aggregate statistics for a player."""
    games = get_player_game_log(player_id)
    return get_player_season_stats_from_games(games)
# --------------------------------------------------
# ROLLING PERFORMANCE
# --------------------------------------------------

def get_rolling_trends_from_games(games, window=5):
    """Calculate recent performance across the last N played games."""

    if window < 1:
        raise ValueError("Window must be at least 1.")

    played_games = [
        game for game in games
        if not game["did_not_play"] and game["minutes"] > 0
    ]

    recent_games = played_games[-window:]

    if not recent_games:
        return None

    def get_rolling_trends(player_id, window=5):
        """Retrieve and calculate rolling trends for a player."""

        games = get_player_game_log(player_id)
        return get_rolling_trends_from_games(games, window)

    stats = [
        "points", "rebounds", "assists",
        "turnovers", "steals", "blocks"
    ]

    result = {
        "games_in_window": len(recent_games),
        "window": window,
        "sample_complete": len(recent_games) == window
    }

    for stat in stats:
        result[f"{stat}_avg"] = (
            sum(game[stat] for game in recent_games)
            / len(recent_games)
        )

    result["average_minutes"] = (
        sum(game["minutes"] for game in recent_games)
        / len(recent_games)
    )

    total_points = sum(game["points"] for game in recent_games)
    total_fga = sum(game["fga"] for game in recent_games)
    total_fta = sum(game["fta"] for game in recent_games)

    ts_denominator = 2 * (total_fga + 0.44 * total_fta)

    result["average_ts_pct"] = (
        total_points / ts_denominator
        if ts_denominator > 0 else None
    )

    return result

def get_rolling_trends(player_id, window=5):
    """Retrieve and calculate rolling trends for a player."""
    games = get_player_game_log(player_id)
    return get_rolling_trends_from_games(games, window)
# --------------------------------------------------
# BASIC TEST
# --------------------------------------------------

if __name__ == "__main__":

    conn = get_connection()

    players = conn.execute("""
        SELECT player_id, player_name
        FROM players
        LIMIT 5
    """).fetchall()

    conn.close()

    print("\nSTATISTICS ENGINE TEST\n")

    for player in players:
        player_id = player["player_id"]

        stats = get_player_season_stats(player_id)

        print("=" * 45)
        print(player["player_name"])

        if stats:
            print("Games:", stats["games_played"])
            print("PPG:", round(stats["ppg"], 2))
            print("RPG:", round(stats["rpg"], 2))
            print("APG:", round(stats["apg"], 2))

            if stats["ts_pct"] is not None:
                print("TS%:", round(stats["ts_pct"] * 100, 1))

            if stats["efg_pct"] is not None:
                print("eFG%:", round(stats["efg_pct"] * 100, 1))

            print("Points per 40:", round(stats["points_per_40"], 2))
        else:
            print("No completed game statistics.")
