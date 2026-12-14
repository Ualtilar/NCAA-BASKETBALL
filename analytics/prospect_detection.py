
from pathlib import Path
import sys
import json

# Allow imports when running this file directly
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from analytics.statistics import (
    get_connection,
    get_player_game_log,
    get_player_season_stats_from_games,
    iter_player_game_logs
)

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

MIN_GAMES_FOR_RANKING = 5
MIN_MINUTES_FOR_RANKING = 80

MIN_GAMES_FOR_MONITORING = 2
MIN_MINUTES_FOR_MONITORING = 25


# --------------------------------------------------
# SCORING UTILITIES
# --------------------------------------------------

def clamp(value, minimum=0, maximum=100):
    return max(minimum, min(maximum, value))


def scale(value, low, high):
    """Convert a metric into a 0-100 score."""

    if value is None:
        return 0

    if high <= low:
        return 0

    return clamp((value - low) / (high - low) * 100)


def weighted_score(components):
    """
    components:
    {
        metric_name: (score, weight)
    }
    """

    available = [
        (score, weight)
        for score, weight in components.values()
        if score is not None
    ]

    if not available:
        return 0

    total_weight = sum(weight for _, weight in available)

    if total_weight == 0:
        return 0

    return sum(
        score * weight for score, weight in available
    ) / total_weight



def normalize_position(position):

    if not position:
        return "Unknown"

    position = str(position).upper().strip()

    if position in ("G", "PG", "SG"):
        return "Guard"

    if position in ("F", "SF", "PF"):
        return "Forward"

    if position == "C":
        return "Center"

    return "Unknown"


def calculate_recent_form(games_log, window=5):
    """
    Calculate recent performance and compare two consecutive
    windows of played games.

    DNP and zero-minute records are excluded.
    Shooting percentages are calculated from aggregate attempts.
    """

    played_games = [
        game for game in games_log
        if game["did_not_play"] is not True
        and game["minutes"] > 0
    ]

    def summarize(games):
        if not games:
            return None

        count = len(games)

        result = {
            "games": count,
            "ppg": sum(g["points"] for g in games) / count,
            "rpg": sum(g["rebounds"] for g in games) / count,
            "apg": sum(g["assists"] for g in games) / count,
        }

        total_fga = sum(g["fga"] for g in games)
        total_fta = sum(g["fta"] for g in games)
        total_3pa = sum(g["three_pa"] for g in games)
        total_3pm = sum(g["three_pm"] for g in games)
        total_points = sum(g["points"] for g in games)

        ts_attempts = total_fga + (0.44 * total_fta)

        result["ts_pct"] = (
            total_points / (2 * ts_attempts)
            if ts_attempts > 0 else None
        )

        result["three_pct"] = (
            total_3pm / total_3pa
            if total_3pa > 0 else None
        )

        return {
            key: round(value, 4) if value is not None else None
            for key, value in result.items()
            if key != "games"
        } | {"games": count}

    if len(played_games) < window:
        return {
            "status": "Insufficient Sample",
            "games_available": len(played_games),
            "recent": None,
            "previous": None,
            "changes": None
        }

    recent_games = played_games[-window:]
    recent = summarize(recent_games)

    if len(played_games) < window * 2:
        return {
            "status": "Recent Sample Only",
            "games_available": len(played_games),
            "recent": recent,
            "previous": None,
            "changes": None
        }

    previous_games = played_games[-(window * 2):-window]
    previous = summarize(previous_games)

    changes = {}

    for metric in ("ppg", "rpg", "apg"):
        changes[metric] = round(
            recent[metric] - previous[metric], 4
        )

    for metric in ("ts_pct", "three_pct"):
        if recent[metric] is not None and previous[metric] is not None:
            changes[f"{metric}_percentage_points"] = round(
                (recent[metric] - previous[metric]) * 100, 2
            )
        else:
            changes[f"{metric}_percentage_points"] = None

    return {
        "status": "Comparison Available",
        "games_available": len(played_games),
        "recent": recent,
        "previous": previous,
        "changes": changes
    }


# --------------------------------------------------
# PLAYER EVALUATION
# --------------------------------------------------

def evaluate_player(player_id, player_name, position, games_log=None):


    if games_log is None:
        games_log = get_player_game_log(player_id)

    stats = get_player_season_stats_from_games(games_log)

    if not stats:
        return None

    games = stats["games_played"]
    minutes = stats["total_minutes"]

    ppg = stats["ppg"]
    rpg = stats["rpg"]
    apg = stats["apg"]

    spg = stats["spg"]
    bpg = stats["bpg"]

    ts_pct = stats["ts_pct"]
    efg_pct = stats["efg_pct"]
    three_pct = stats["three_pct"]

    ast_to = stats["ast_to"]

    # --------------------------------------------------
    # SAMPLE RELIABILITY
    # --------------------------------------------------

    if games < MIN_GAMES_FOR_MONITORING or minutes < MIN_MINUTES_FOR_MONITORING:
        category = "Insufficient Sample"

    elif games < MIN_GAMES_FOR_RANKING or minutes < MIN_MINUTES_FOR_RANKING:
        category = "Player to Monitor"

    else:
        category = "Eligible for Ranking"

    # --------------------------------------------------
    # SCORING SCORE
    # --------------------------------------------------

    scoring_score = scale(ppg, 3, 20)

    # --------------------------------------------------
    # EFFICIENCY SCORE
    # --------------------------------------------------

    efficiency_score = weighted_score({
        "TS%": (
            scale(ts_pct, 0.40, 0.65)
            if ts_pct is not None else None,
            0.65
        ),

        "eFG%": (
            scale(efg_pct, 0.35, 0.60)
            if efg_pct is not None else None,
            0.35
        )
    })

    # --------------------------------------------------
    # PLAYMAKING SCORE
    # --------------------------------------------------

    playmaking_score = weighted_score({
        "Assists": (
            scale(apg, 0, 7),
            0.65
        ),

        "Assist/Turnover": (
            scale(ast_to, 0.5, 3),
            0.35
        ) if ast_to is not None else (None, 0.35)
    })

    # --------------------------------------------------
    # REBOUNDING SCORE
    # --------------------------------------------------

    rebounding_score = scale(rpg, 0, 12)

    # --------------------------------------------------
    # DEFENSIVE PRODUCTION SCORE
    # --------------------------------------------------

    defensive_score = weighted_score({
        "Steals": (
            scale(spg, 0, 3),
            0.55
        ),

        "Blocks": (
            scale(bpg, 0, 3),
            0.45
        )
    })

    # --------------------------------------------------
    # OVERALL STATISTICAL SCORE
    # --------------------------------------------------

    overall_score = weighted_score({
        "Scoring": (scoring_score, 0.25),
        "Efficiency": (efficiency_score, 0.25),
        "Playmaking": (playmaking_score, 0.20),
        "Rebounding": (rebounding_score, 0.15),
        "Defense": (defensive_score, 0.15)
    })

    # --------------------------------------------------
    # SAMPLE CONFIDENCE
    # --------------------------------------------------

    game_confidence = min(games / 10, 1)
    minute_confidence = min(minutes / 300, 1)

    sample_confidence = (
        0.60 * game_confidence +
        0.40 * minute_confidence
    ) * 100

    # --------------------------------------------------
    # FINAL CATEGORY
    # --------------------------------------------------

    if category == "Eligible for Ranking":

        if overall_score >= 65:
            category = "Emerging Prospect"

        elif overall_score >= 45:
            category = "Player to Monitor"

        else:
            category = "Statistical Development Candidate"

    # --------------------------------------------------
    # RECENT PERFORMANCE
    # --------------------------------------------------

    recent_form = calculate_recent_form(
        games_log,
        window=5
    )

    recent_ppg = (
        recent_form["recent"]["ppg"]
        if recent_form["recent"] is not None
        else None
    )

    # --------------------------------------------------
    # RETURN PLAYER PROFILE
    # --------------------------------------------------

    return {
        "player_id": player_id,
        "player_name": player_name,
        "position": normalize_position(position),

        "games": games,
        "minutes": round(minutes, 1),

        "ppg": round(ppg, 2),
        "rpg": round(rpg, 2),
        "apg": round(apg, 2),
        "spg": round(spg, 2),
        "bpg": round(bpg, 2),

        "ts_pct": ts_pct,
        "efg_pct": efg_pct,
        "three_pct": three_pct,

        "scoring_score": round(scoring_score, 1),
        "efficiency_score": round(efficiency_score, 1),
        "playmaking_score": round(playmaking_score, 1),
        "rebounding_score": round(rebounding_score, 1),
        "defensive_score": round(defensive_score, 1),

        "prospect_score": round(overall_score, 1),
        "sample_confidence": round(sample_confidence, 1),

        "recent_ppg": (
            round(recent_ppg, 2)
            if recent_ppg is not None else None
        ),
        "recent_form": recent_form,

        "category": category
    }


# --------------------------------------------------
# DATABASE-WIDE PROSPECT DETECTION
# --------------------------------------------------


def detect_prospects():

    # Load official ESPN Division I team IDs.
    d1_file = BASE_DIR / "data" / "division_one_teams.json"

    with open(d1_file, "r", encoding="utf-8") as file:
        d1_teams = [
            str(team_id)
            for team_id in json.load(file)
        ]

    if not d1_teams:
        raise ValueError("Division I team list is empty.")

    conn = get_connection()

    try:
        placeholders = ",".join("?" for _ in d1_teams)


        players = conn.execute(f"""
            SELECT DISTINCT
                p.player_id,
                p.player_name,
                p.position
            FROM players p
            INNER JOIN player_game_stats pgs
                ON p.player_id = pgs.player_id
            INNER JOIN games g
                ON g.game_id = pgs.game_id
            WHERE CAST(pgs.espn_team_id AS TEXT)
                IN ({placeholders})
              AND g.completed = 1
              AND g.game_date >= ?
        """, (*d1_teams, "2026-11-01")).fetchall()


        # Match the ordering of the streamed game logs.
        players = sorted(
            players,
            key=lambda player: str(player["player_id"])
        )

        # One database cursor for all completed D-I game logs.
        game_logs = iter(iter_player_game_logs(
            conn,
            season_start="2026-11-01"
        ))
        current_log = next(game_logs, None)

        results = []

        for player in players:

            player_id = str(player["player_id"])

            # Advance the stream until it reaches this player.
            while (
                current_log is not None
                and current_log[0] < player_id
            ):
                current_log = next(game_logs, None)

            if (
                current_log is not None
                and current_log[0] == player_id
            ):
                player_games = current_log[1]
                current_log = next(game_logs, None)
            else:
                player_games = []

            evaluation = evaluate_player(
                player["player_id"],
                player["player_name"],
                player["position"],
                games_log=player_games
            )

            if evaluation:
                results.append(evaluation)

            else:
                results.append({
                    "player_id": player["player_id"],
                    "player_name": player["player_name"],
                    "position": player["position"],
                    "games": 0,
                    "minutes": 0,
                    "ppg": 0,
                    "rpg": 0,
                    "apg": 0,
                    "spg": 0,
                    "bpg": 0,
                    "ts_pct": None,
                    "efg_pct": None,
                    "three_pct": None,
                    "scoring_score": 0,
                    "efficiency_score": 0,
                    "playmaking_score": 0,
                    "rebounding_score": 0,
                    "defensive_score": 0,
                    "prospect_score": 0,
                    "sample_confidence": 0,
                    "recent_ppg": None,
                    "category": "Not Yet Evaluated"
                })

        results.sort(
            key=lambda player: player["prospect_score"],
            reverse=True
        )

        return results

    finally:
        conn.close()

# --------------------------------------------------
# REPORTING
# --------------------------------------------------

def print_prospect_report():

    players = detect_prospects()

    print("\n" + "=" * 65)
    print("NCAA BASKETBALL PROSPECT DETECTION SYSTEM")
    print("=" * 65)

    print("\nTOTAL PLAYERS EVALUATED:", len(players))

    categories = [
        "Emerging Prospect",
        "Player to Monitor",
        "Statistical Development Candidate",
        "Insufficient Sample",
        "Not Yet Evaluated"
    ]

    for category in categories:

        selected = [
            player for player in players
            if player["category"] == category
        ]

        print("\n" + "-" * 65)
        print(category.upper(), "|", len(selected), "PLAYERS")
        print("-" * 65)

        for player in selected[:15]:

            print(
                f"\n{player['player_name']} ({player['position']})"
            )

            print(
                f"Score: {player['prospect_score']}/100"
                f" | Confidence: {player['sample_confidence']}%"
            )

            print(
                f"GP: {player['games']}"
                f" | MIN: {player['minutes']}"
            )

            print(
                f"PPG: {player['ppg']}"
                f" | RPG: {player['rpg']}"
                f" | APG: {player['apg']}"
            )

            if player["ts_pct"] is not None:
                print(
                    f"TS%: {player['ts_pct'] * 100:.1f}%"
                )

            if player["recent_ppg"] is not None:
                print(
                    f"Recent PPG: {player['recent_ppg']}"
                )


# --------------------------------------------------
# MAIN
# --------------------------------------------------

if __name__ == "__main__":
    print_prospect_report()
