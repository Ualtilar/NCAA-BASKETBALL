
import json

from analytics.statistics import get_connection, get_player_game_log


def get_player_context(player_id, window=5):
    """
    Analyze a player's playmaking and teammate shooting
    over their latest five completed games.

    Use window=None for all available games.
    """

    games = get_player_game_log(player_id)

    games = [
        game for game in games
        if game.get("did_not_play") is not True
        and (game.get("minutes") or 0) > 0
    ]

    if window is not None:
        games = games[-window:]

    if not games:
        return {"status": "Insufficient Data"}

    total_assists = sum(g.get("assists") or 0 for g in games)
    total_turnovers = sum(g.get("turnovers") or 0 for g in games)

    teammate_fgm = 0
    teammate_fga = 0
    valid_games = 0

    connection = get_connection()

    try:
        for game in games:
            rows = connection.execute(
                """
                SELECT player_id, stats_json
                FROM player_game_stats
                WHERE game_id = ?
                  AND espn_team_id = ?
                """,
                (game["game_id"], str(game["espn_team_id"]))
            ).fetchall()

            if not rows:
                continue

            valid_games += 1

            for row in rows:
                if str(row["player_id"]) == str(player_id):
                    continue

                player = json.loads(row["stats_json"])

                if player.get("did_not_play") is True:
                    continue

                try:
                    made, attempted = map(
                        int, player.get("FG", "0-0").split("-")
                    )
                except (ValueError, AttributeError):
                    made, attempted = 0, 0

                teammate_fgm += made
                teammate_fga += attempted

    finally:
        connection.close()

    return {
        "status": "Available",
        "games_analyzed": len(games),
        "games_with_team_data": valid_games,
        "assists": total_assists,
        "assists_per_game": round(total_assists / len(games), 2),
        "turnovers": total_turnovers,
        "ast_to": (
            round(total_assists / total_turnovers, 2)
            if total_turnovers else None
        ),
        "teammate_fgm": teammate_fgm,
        "teammate_fga": teammate_fga,
        "teammate_fg_pct": (
            round(teammate_fgm / teammate_fga * 100, 2)
            if teammate_fga else None
        ),
        "sample_warning": (
            "Limited sample" if len(games) < 5
            else "Five-game sample"
        )
    }



def generate_contextual_alerts(context):
    alerts = []

    if context.get("status") != "Available":
        return alerts

    # Alert 1: Poor teammate finishing
    attempts = context.get("teammate_fga", 0)
    fg_pct = context.get("teammate_fg_pct")

    if (
        attempts >= 40
        and fg_pct is not None
        and fg_pct < 40
    ):
        alerts.append({
            "type": "LOW_TEAMMATE_FINISHING",
            "severity": "Review",
            "message": (
                f"Teammates shot {fg_pct}% "
                f"({context['teammate_fgm']}/{attempts}) "
                f"across {context['games_analyzed']} games."
            ),
            "interpretation": (
                "Poor teammate finishing may provide context "
                "for the player's assist production. Film review "
                "is needed to assess pass quality."
            )
        })

    # Alert 2: High-efficiency playmaking
    games = context.get("games_analyzed", 0)
    assists_per_game = context.get("assists_per_game", 0)
    ast_to = context.get("ast_to")

    if (
        games >= 5
        and assists_per_game >= 4
        and ast_to is not None
        and ast_to >= 3
    ):
        alerts.append({
            "type": "HIGH_EFFICIENCY_PLAYMAKING",
            "severity": "Positive",
            "message": (
                f"Player averages {assists_per_game} assists "
                f"per game with a {ast_to} AST/TO ratio "
                f"across {games} games."
            ),
            "interpretation": (
                "The player demonstrates productive playmaking "
                "with relatively few turnovers. Review film to "
                "evaluate creation quality and decision-making."
            )
        })

    return alerts

def compare_playmaking_context(player_id):
    """Compare the latest five games with the previous five."""

    recent = get_player_context(player_id, window=5)
    previous = get_player_context(player_id, window=10)

    # We need ten games for a valid comparison.
    if recent.get("games_analyzed", 0) < 5:
        return {"status": "Insufficient Sample"}

    # Retrieve the player's full chronological game log.
    games = get_player_game_log(player_id)

    played = [
        game for game in games
        if game.get("did_not_play") is not True
        and (game.get("minutes") or 0) > 0
    ]

    if len(played) < 10:
        return {"status": "Insufficient Sample"}

    # Calculate the two periods separately.
    earlier_games = played[-10:-5]
    later_games = played[-5:]

    # Helper to calculate teammate shooting and assists.
    def summarize(period):
        total_assists = sum(g.get("assists") or 0 for g in period)
        total_turnovers = sum(g.get("turnovers") or 0 for g in period)

        connection = get_connection()
        fgm = 0
        fga = 0

        try:
            for game in period:
                rows = connection.execute(
                    """
                    SELECT player_id, stats_json
                    FROM player_game_stats
                    WHERE game_id = ?
                      AND espn_team_id = ?
                    """,
                    (game["game_id"], str(game["espn_team_id"]))
                ).fetchall()

                for row in rows:
                    if str(row["player_id"]) == str(player_id):
                        continue

                    teammate = json.loads(row["stats_json"])

                    if teammate.get("did_not_play") is True:
                        continue

                    try:
                        made, attempted = map(
                            int, teammate.get("FG", "0-0").split("-")
                        )
                    except (ValueError, AttributeError):
                        made, attempted = 0, 0

                    fgm += made
                    fga += attempted
        finally:
            connection.close()

        return {
            "games": len(period),
            "assists_per_game": round(total_assists / len(period), 2),
            "turnovers": total_turnovers,
            "ast_to": (
                round(total_assists / total_turnovers, 2)
                if total_turnovers else None
            ),
            "teammate_fgm": fgm,
            "teammate_fga": fga,
            "teammate_fg_pct": (
                round(fgm / fga * 100, 2) if fga else None
            )
        }

    earlier = summarize(earlier_games)
    later = summarize(later_games)

    return {
        "status": "Available",
        "previous_five": earlier,
        "latest_five": later,
        "change": {
            "assists_per_game": round(
                later["assists_per_game"] - earlier["assists_per_game"], 2
            ),
            "teammate_fg_pct": (
                round(
                    later["teammate_fg_pct"] - earlier["teammate_fg_pct"], 2
                )
                if later["teammate_fg_pct"] is not None
                and earlier["teammate_fg_pct"] is not None
                else None
            )
        }
    }

def generate_playmaking_trend_alert(comparison):
    """
    Flag simultaneous declines in assists and teammate shooting.

    Provisional thresholds:
    - At least five games in each period.
    - At least 40 teammate field-goal attempts per period.
    - Assists decline by at least 1.0 per game.
    - Teammate FG% declines by at least 5 percentage points.
    """
    alerts = []

    if comparison.get("status") != "Available":
        return alerts

    previous = comparison.get("previous_five", {})
    latest = comparison.get("latest_five", {})
    changes = comparison.get("change", {})

    if previous.get("games", 0) < 5 or latest.get("games", 0) < 5:
        return alerts

    if previous.get("teammate_fga", 0) < 40:
        return alerts

    if latest.get("teammate_fga", 0) < 40:
        return alerts

    assists_change = changes.get("assists_per_game")
    shooting_change = changes.get("teammate_fg_pct")

    if assists_change is None or shooting_change is None:
        return alerts

    if assists_change <= -1.0 and shooting_change <= -5.0:
        alerts.append({
            "type": "DECLINING_PLAYMAKING_WITH_LOW_TEAMMATE_FINISHING",
            "severity": "Review",
            "message": (
                f"Assists declined from "
                f"{previous['assists_per_game']} to "
                f"{latest['assists_per_game']} per game, while "
                f"teammate FG% declined from "
                f"{previous['teammate_fg_pct']}% to "
                f"{latest['teammate_fg_pct']}%."
            ),
            "interpretation": (
                "The decline in teammate shooting may be contributing "
                "to reduced assist production. This does not establish "
                "causation or prove that the player's passing quality "
                "has remained constant. Review film for pass quality, "
                "shot selection, and changes in role or teammates."
            ),
            "evidence": {
                "assists_per_game_change": assists_change,
                "teammate_fg_pct_change": shooting_change,
                "previous_five_games": previous["games"],
                "latest_five_games": latest["games"]
            }
        })

    return alerts
