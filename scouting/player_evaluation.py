from analytics.prospect_detection import evaluate_player
from analytics.contextual_intelligence import (
    compare_playmaking_context,
    generate_playmaking_trend_alert
)
from analytics.statistics import get_player_game_log

# --------------------------------------------------
# INITIAL DESCRIPTIVE INDICATORS
# These are provisional heuristics, not validated
# scouting benchmarks.
# --------------------------------------------------

STRONG_SCORING_PPG = 15.0
STRONG_TS_PCT = 0.58
LOW_TS_PCT = 0.48
STRONG_THREE_PCT = 0.38
LOW_THREE_PCT = 0.30
STRONG_APG = 4.0
STRONG_RPG = 8.0
STRONG_STOCKS = 2.5  # Steals + blocks per game


# --------------------------------------------------
# HELPERS
# --------------------------------------------------

def format_percentage(value):
    if value is None:
        return "Unavailable"

    return f"{value * 100:.1f}%"


def add_finding(findings, title, evidence, interpretation):
    findings.append({
        "title": title,
        "evidence": evidence,
        "interpretation": interpretation
    })


# --------------------------------------------------
# STATISTICAL STRENGTHS
# --------------------------------------------------

def identify_strengths(player):

    strengths = []

    if player["ppg"] >= STRONG_SCORING_PPG:
        add_finding(
            strengths,
            "Scoring production",
            f"{player['ppg']:.1f} points per game",
            "Strong scoring volume in the available sample."
        )

    if (
        player["ts_pct"] is not None
        and player["ts_pct"] >= STRONG_TS_PCT
    ):
        add_finding(
            strengths,
            "Scoring efficiency",
            f"True shooting: {format_percentage(player['ts_pct'])}",
            "The available shooting results indicate strong overall efficiency."
        )

    if (
        player["three_pct"] is not None
        and player["three_pct"] >= STRONG_THREE_PCT
    ):
        add_finding(
            strengths,
            "Three-point shooting",
            f"Three-point percentage: {format_percentage(player['three_pct'])}",
            "The recorded three-point percentage is encouraging. Attempt volume should be checked."
        )

    if player["apg"] >= STRONG_APG:
        add_finding(
            strengths,
            "Playmaking production",
            f"{player['apg']:.1f} assists per game",
            "Meaningful assist production in the available sample."
        )

    if player["rpg"] >= STRONG_RPG:
        add_finding(
            strengths,
            "Rebounding production",
            f"{player['rpg']:.1f} rebounds per game",
            "Strong raw rebounding production. Role and position should be considered."
        )

    stocks = player["spg"] + player["bpg"]

    if stocks >= STRONG_STOCKS:
        add_finding(
            strengths,
            "Defensive statistical activity",
            f"{stocks:.1f} combined steals and blocks per game",
            "The box-score data shows activity in these defensive categories."
        )

    return strengths


# --------------------------------------------------
# AREAS TO INVESTIGATE
# --------------------------------------------------

def identify_investigation_areas(player):

    areas = []

    if (
        player["ts_pct"] is not None
        and player["ts_pct"] < LOW_TS_PCT
    ):
        add_finding(
            areas,
            "Scoring efficiency",
            f"True shooting: {format_percentage(player['ts_pct'])}",
            "Review shot selection, finishing, free-throw generation and shooting consistency."
        )

    if (
        player["three_pct"] is not None
        and player["three_pct"] < LOW_THREE_PCT
    ):
        add_finding(
            areas,
            "Three-point shooting",
            f"Three-point percentage: {format_percentage(player['three_pct'])}",
            "Review shooting mechanics and attempt volume before drawing conclusions."
        )

    if player["apg"] < 1.5:
        add_finding(
            areas,
            "Playmaking production",
            f"{player['apg']:.1f} assists per game",
            "Passing responsibility and creation role should be examined on film."
        )

    if not areas:
        areas.append({
            "title": "No major statistical flags",
            "evidence": "Available box-score indicators",
            "interpretation": (
                "No investigation flags were triggered by the initial "
                "heuristics. This does not establish that the player has "
                "no weaknesses."
            )
        })

    return areas


# --------------------------------------------------
# RECENT PERFORMANCE
# --------------------------------------------------



def evaluate_recent_form(player):
    form = player.get("recent_form")

    if not form:
        return {
            "status": "Insufficient Sample",
            "interpretation": "Recent-form data is unavailable."
        }

    status = form["status"]
    recent = form.get("recent")
    previous = form.get("previous")
    changes = form.get("changes")

    if status == "Insufficient Sample":
        return {
            "status": status,
            "games_available": form["games_available"],
            "recent_ppg": None,
            "season_ppg": player.get("ppg"),
            "difference": None,
            "interpretation": (
                "At least five played games are required "
                "to evaluate recent performance."
            )
        }

    if status == "Recent Sample Only":
        return {
            "status": status,
            "games_available": form["games_available"],
            "recent": recent,
            "previous": None,
            "changes": None,
            "interpretation": (
                "Recent production is available, but at least "
                "ten played games are required to compare "
                "two consecutive five-game windows."
            )
        }

    return {
        "status": status,
        "games_available": form["games_available"],
        "recent": recent,
        "previous": previous,
        "changes": changes,
        "interpretation": (
            "Comparison of the latest five played games "
            "against the five played games immediately before them. "
            "Changes are descriptive, not proof of a sustained trend."
        )
    }


# --------------------------------------------------
# SAMPLE LIMITATIONS
# --------------------------------------------------

def identify_sample_limitations(player):

    limitations = []

    if player["games"] < 5:
        limitations.append(
            "Fewer than five games are available. "
            "Performance conclusions are preliminary."
        )

    if player["minutes"] < 80:
        limitations.append(
            "Fewer than 80 total minutes are available. "
            "Statistical production may be unstable."
        )

    if player["three_pct"] is not None:
        limitations.append(
            "Three-point attempt volume is not included in this "
            "profile, so three-point percentage needs further context."
        )

    limitations.extend([
        "The current evaluation does not incorporate age, height, "
        "wingspan, athletic testing or physical measurements.",
        "The current evaluation does not assess film, defensive "
        "positioning, decision-making or off-ball movement.",
        "Competition level, opponent quality and player role "
        "are not yet incorporated.",
        "The prospect score is a preliminary statistical score, "
        "not a validated professional scouting grade."
    ])

    return limitations


# --------------------------------------------------
# SCOUTING SUMMARY
# --------------------------------------------------

def create_summary(player, strengths, areas):

    if player["games"] < 2 or player["minutes"] < 25:
        sample_description = "very limited"
    elif player["games"] < 5 or player["minutes"] < 80:
        sample_description = "limited"
    else:
        sample_description = "more established"

    strongest_component = max(
        [
            ("Scoring", player["scoring_score"]),
            ("Efficiency", player["efficiency_score"]),
            ("Playmaking", player["playmaking_score"]),
            ("Rebounding", player["rebounding_score"]),
            ("Defense", player["defensive_score"])
        ],
        key=lambda item: item[1]
    )

    return (
        f"{player['player_name']} is currently classified as "
        f"{player['category']}, with a statistical score of "
        f"{player['prospect_score']}/100. The available sample is "
        f"{sample_description} ({player['games']} games and "
        f"{player['minutes']} minutes). The strongest scoring "
        f"component is {strongest_component[0]} "
        f"({strongest_component[1]}/100). "
        f"The evaluation identifies {len(strengths)} positive "
        f"statistical indicators and {len(areas)} areas or "
        f"notes for further investigation. Video and additional "
        f"player context are required before making a recruitment "
        f"recommendation."
    )


# --------------------------------------------------
# CONTEXTUAL INTELLIGENCE
# --------------------------------------------------

def evaluate_contextual_intelligence(player_id):

    comparison = compare_playmaking_context(player_id)

    if comparison.get("status") != "Available":
        return {
            "status": "Insufficient Sample",
            "comparison": None,
            "alerts": [],
            "interpretation": (
                "At least ten played games are required to compare "
                "two consecutive five-game periods."
            )
        }

    alerts = generate_playmaking_trend_alert(comparison)

    return {
        "status": "Available",
        "comparison": comparison,
        "alerts": alerts,
        "interpretation": (
            "Contextual comparisons describe relationships between "
            "player production and teammate shooting. They do not "
            "establish causation. Film review is required."
        )
    }

# --------------------------------------------------
# MAIN SCOUTING REPORT
# --------------------------------------------------

def generate_scouting_report(player_id, player_name, position):
    current_season_games = get_player_game_log(
        player_id,
        season_start="2026-11-01"


    )

    player = evaluate_player(
        player_id,
        player_name,
        position,
        games_log=current_season_games
    )
    if player is None:
        return None

    strengths = identify_strengths(player)
    areas = identify_investigation_areas(player)
    recent_form = evaluate_recent_form(player)
    limitations = identify_sample_limitations(player)
    contextual_intelligence = evaluate_contextual_intelligence(player_id)

    score_breakdown = {
        "scoring": player["scoring_score"],

        "efficiency": player["efficiency_score"],
        "playmaking": player["playmaking_score"],
        "rebounding": player["rebounding_score"],
        "defense": player["defensive_score"]
    }

    return {
        "player": {
            "player_id": player["player_id"],
            "name": player["player_name"],
            "position": player["position"]
        },

        "overview": {
            "category": player["category"],
            "prospect_score": player["prospect_score"],
            "sample_confidence": player["sample_confidence"],
            "games": player["games"],
            "minutes": player["minutes"]
        },

        "statistical_profile": {
            "ppg": player["ppg"],
            "rpg": player["rpg"],
            "apg": player["apg"],
            "spg": player["spg"],
            "bpg": player["bpg"],
            "ts_pct": player["ts_pct"],
            "efg_pct": player["efg_pct"],
            "three_pct": player["three_pct"]
        },

        "score_breakdown": score_breakdown,
        "strengths": strengths,
        "areas_to_investigate": areas,
        "recent_form": recent_form,
        "recent_form": recent_form,
        "contextual_intelligence": contextual_intelligence,
        "limitations": limitations,
        "summary": create_summary(
            player,
            strengths,
            areas
        )
    }
