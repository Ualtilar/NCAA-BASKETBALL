
import streamlit as st
import pandas as pd

from analytics.statistics import (
    search_players,
    get_player_game_log,
    get_player_season_stats,
    get_rolling_trends,
)

from scouting.player_evaluation import generate_scouting_report


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="NCAA Scouting",
    page_icon="🏀",
    layout="wide",
)

st.title("NCAA Scouting")
st.caption("Division I Prospect Discovery & Evaluation")

st.divider()


# --------------------------------------------------
# HELPERS
# --------------------------------------------------

def format_pct(value):
    if value is None:
        return "N/A"
    return f"{value * 100:.1f}%"


def format_number(value, decimals=1):
    if value is None:
        return "N/A"
    return f"{value:.{decimals}f}"


def display_metric(label, value):
    st.metric(label, value)


def display_scouting_items(items):
    for item in items:
        if isinstance(item, dict):
            with st.container(border=True):
                st.markdown(f"**{item.get('title', 'Scouting observation')}**")

                if item.get("evidence"):
                    st.caption(f"Evidence: {item['evidence']}")

                if item.get("interpretation"):
                    st.write(item["interpretation"])
        else:
            st.markdown(f"- {item}")

# --------------------------------------------------
# PLAYER SEARCH
# --------------------------------------------------

st.subheader("Player Search")

search_term = st.text_input(
    "Search for a player",
    placeholder="Enter a player name...",
)

players = search_players(search_term, limit=100)

if not players:
    st.warning("No players found.")
    st.stop()

player_options = {
    f"{p['player_name']} | {p['position'] or 'Unknown'} | ID: {p['player_id']}": p
    for p in players
}

selected_label = st.selectbox(
    "Select player",
    options=list(player_options.keys()),
)

selected_player = player_options[selected_label]

player_id = selected_player["player_id"]
player_name = selected_player["player_name"]
position = selected_player["position"] or "Unknown"


# --------------------------------------------------
# LOAD PLAYER DATA
# --------------------------------------------------

game_log = get_player_game_log(player_id)
season_stats = get_player_season_stats(player_id)
rolling_stats = get_rolling_trends(player_id)

if not game_log or not season_stats:
    st.warning("This player does not have completed Division I game statistics.")
    st.stop()

report = generate_scouting_report(
    player_id,
    player_name,
    position,
)

if report is None:
    st.warning("The scouting engine could not generate an evaluation.")
    st.stop()


# --------------------------------------------------
# PLAYER HEADER
# --------------------------------------------------

st.divider()

st.header(report["player"]["name"])

st.caption(
    f"Position: {report['player']['position']} | "
    f"ESPN Player ID: {report['player']['player_id']}"
)

overview = report["overview"]

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Prospect Category", overview["category"])

with col2:
    st.metric(
        "Prospect Score",
        format_number(overview["prospect_score"]),
    )

with col3:
    st.metric(
        "Sample Confidence",
        f"{overview['sample_confidence']:.1f}%",
    )

st.caption(
    f"{overview['games']} completed games | "
    f"{overview['minutes']:.1f} total minutes"
)


# --------------------------------------------------
# SEASON STATISTICS
# --------------------------------------------------

st.divider()
st.subheader("Season Statistical Profile")

stats = report["statistical_profile"]

columns = st.columns(8)

metrics = [
    ("PPG", format_number(stats["ppg"])),
    ("RPG", format_number(stats["rpg"])),
    ("APG", format_number(stats["apg"])),
    ("SPG", format_number(stats["spg"])),
    ("BPG", format_number(stats["bpg"])),
    ("TS%", format_pct(stats["ts_pct"])),
    ("eFG%", format_pct(stats["efg_pct"])),
    ("3P%", format_pct(stats["three_pct"])),
]

for column, (label, value) in zip(columns, metrics):
    with column:
        st.metric(label, value)


# --------------------------------------------------
# FULL SEASON PRODUCTION
# --------------------------------------------------

with st.expander("Full Statistical Breakdown"):
    stat_columns = st.columns(4)

    breakdown = [
        ("Games Played", season_stats["games_played"]),
        ("Minutes Per Game", format_number(season_stats["minutes_per_game"])),
        ("Total Points", season_stats["points"]),
        ("Total Rebounds", season_stats["rebounds"]),
        ("Total Assists", season_stats["assists"]),
        ("Turnovers Per Game", format_number(season_stats["tov_per_game"])),
        ("Field Goal %", format_pct(season_stats["fg_pct"])),
        ("Three Point %", format_pct(season_stats["three_pct"])),
        ("Free Throw %", format_pct(season_stats["ft_pct"])),
        ("Assist/Turnover", format_number(season_stats["ast_to"])),
        ("Offensive Rebounds", season_stats["offensive_rebounds"]),
        ("Defensive Rebounds", season_stats["defensive_rebounds"]),
        ("Points Per 40", format_number(season_stats["points_per_40"])),
        ("Rebounds Per 40", format_number(season_stats["rebounds_per_40"])),
        ("Assists Per 40", format_number(season_stats["assists_per_40"])),
    ]

    for index, (label, value) in enumerate(breakdown):
        with stat_columns[index % 4]:
            st.metric(label, value)


# --------------------------------------------------
# RECENT PERFORMANCE
# --------------------------------------------------

st.divider()
st.subheader("Recent Performance")

if rolling_stats:
    st.caption(
        f"Last {rolling_stats['games_in_window']} played games"
    )

    recent_columns = st.columns(6)

    recent_metrics = [
        ("PPG", rolling_stats["points_avg"]),
        ("RPG", rolling_stats["rebounds_avg"]),
        ("APG", rolling_stats["assists_avg"]),
        ("Turnovers", rolling_stats["turnovers_avg"]),
        ("Minutes", rolling_stats["average_minutes"]),
        ("TS%", rolling_stats["average_ts_pct"]),
    ]

    for column, (label, value) in zip(recent_columns, recent_metrics):
        with column:
            if label == "TS%":
                st.metric(label, format_pct(value))
            else:
                st.metric(label, format_number(value))

    if not rolling_stats["sample_complete"]:
        st.info("Fewer than five played games are available for this recent-form window.")
else:
    st.info("Recent performance is unavailable.")


# --------------------------------------------------
# SCOUTING EVALUATION
# --------------------------------------------------

st.divider()
st.header("Scouting Evaluation")

st.subheader("Overall Assessment")
st.write(report["summary"])


# --------------------------------------------------
# STRENGTHS
# --------------------------------------------------

left, right = st.columns(2)


with left:
    st.subheader("Identified Strengths")

    if report["strengths"]:
        display_scouting_items(report["strengths"])
    else:
        st.write("No strengths identified by the current evaluation model.")



# --------------------------------------------------
# AREAS TO INVESTIGATE
# --------------------------------------------------


with right:
    st.subheader("Areas to Investigate")

    if report["areas_to_investigate"]:
        display_scouting_items(report["areas_to_investigate"])
    else:
        st.write("No investigation areas identified.")



# --------------------------------------------------
# SCORE BREAKDOWN
# --------------------------------------------------

st.divider()
st.subheader("Evaluation Score Breakdown")

scores = report["score_breakdown"]

score_df = pd.DataFrame(
    {
        "Category": list(scores.keys()),
        "Score": list(scores.values()),
    }
)

st.bar_chart(
    score_df.set_index("Category"),
    horizontal=True,
)


# --------------------------------------------------
# RECENT FORM EVALUATION
# --------------------------------------------------

st.divider()
st.subheader("Recent Form Evaluation")

recent_form = report["recent_form"]

st.write(f"**Status:** {recent_form['status']}")

if recent_form.get("interpretation"):
    st.write(recent_form["interpretation"])


# --------------------------------------------------
# CONTEXTUAL INTELLIGENCE
# --------------------------------------------------

st.divider()
st.subheader("Contextual Intelligence")

context = report["contextual_intelligence"]

st.write(f"**Status:** {context['status']}")

if context.get("interpretation"):
    st.write(context["interpretation"])

comparison = context.get("comparison")

if comparison:
    st.json(comparison)

alerts = context.get("alerts", [])

if alerts:
    for alert in alerts:
        st.warning(
            f"**{alert['severity']}: {alert['message']}**\n\n"
            f"{alert['interpretation']}"
        )
else:
    st.info("No contextual alerts are currently available.")


# --------------------------------------------------
# SAMPLE LIMITATIONS
# --------------------------------------------------

st.divider()
st.subheader("Sample Limitations")

limitations = report["limitations"]

if limitations:
    for limitation in limitations:
        st.warning(limitation)
else:
    st.success("No sample limitations were identified by the current model.")


# --------------------------------------------------
# GAME LOG
# --------------------------------------------------

st.divider()
st.subheader("Player Game Log")

played_games = [
    game for game in game_log
    if not game["did_not_play"] and game["minutes"] > 0
]

game_log_df = pd.DataFrame([
    {
        "Team": game["team"],
        "Minutes": round(game["minutes"], 1),
        "Points": game["points"],
        "Rebounds": game["rebounds"],
        "Assists": game["assists"],
        "Steals": game["steals"],
        "Blocks": game["blocks"],
        "Turnovers": game["turnovers"],
        "FG": f"{game['fgm']:.0f}/{game['fga']:.0f}",
        "3PT": f"{game['three_pm']:.0f}/{game['three_pa']:.0f}",
        "FT": f"{game['ftm']:.0f}/{game['fta']:.0f}",
    }
    for game in reversed(played_games)
])

st.dataframe(
    game_log_df,
    use_container_width=True,
    hide_index=True,
)

st.caption(
    "Evaluations are generated from available Division I statistical data. "
    "Contextual alerts are investigative signals, not proof of causation. "
    "Film review and additional scouting evidence remain necessary."
)


# --------------------------------------------------
# ARCHETYPE FIT & OPPONENT EVIDENCE
# --------------------------------------------------

from datetime import date
from pathlib import Path
import json

from analytics.archetype_engine.app_profiles import (
    PRESET_PROFILES,
    build_archetype_profile,
    supported_metric_options,
)
from analytics.archetype_engine.data_adapter import DEFAULT_DB_PATH
from analytics.archetype_engine.metric_registry import METRIC_REGISTRY
from analytics.archetype_engine.opponent_context import DEFAULT_ENRICHMENT_PATH
from analytics.archetype_engine.pipeline import evaluate_profile
from analytics.archetype_engine.reporting import generate_player_report
from analytics.archetype_engine.season_player_features import (
    build_season_player_features,
)


@st.cache_data(show_spinner=False, ttl=600, max_entries=8)
def _cached_archetype_dataset(
    season,
    cutoff_iso,
    database_path,
    database_mtime_ns,
    enrichment_path,
    enrichment_mtime_ns,
):
    # File mtimes are cache-key inputs so completed collector/backfill updates
    # invalidate old cached evaluations without ever writing to the database.
    return build_season_player_features(
        season,
        db_path=database_path,
        enrichment_path=enrichment_path,
        cutoff_date=cutoff_iso,
    )


def _load_available_seasons():
    config_path = Path(__file__).resolve().parent / "data" / "backtest" / "config.json"
    try:
        with config_path.open("r", encoding="utf-8-sig") as handle:
            seasons = json.load(handle).get("seasons", [])
        return seasons or ["2026-27"]
    except (OSError, ValueError, TypeError):
        return ["2026-27"]


def _percent(value):
    if not isinstance(value, (int, float)):
        return "N/A"
    return f"{value * 100:.1f}%"


st.divider()
st.header("Archetype Fit & Opponent Evidence")
st.caption(
    "Evaluate this player against a season-wide Division I comparison group. "
    "Archetype fit, sample reliability, and opponent-based evidence confidence "
    "are displayed separately."
)

with st.form("archetype_evaluation_form"):
    form_col1, form_col2, form_col3 = st.columns(3)
    with form_col1:
        available_seasons = _load_available_seasons()
        default_season = "2026-27" if "2026-27" in available_seasons else available_seasons[-1]
        selected_season = st.selectbox(
            "Season",
            options=available_seasons,
            index=available_seasons.index(default_season),
        )
    with form_col2:
        cutoff = st.date_input(
            "Evaluation cutoff",
            value=date.today(),
        )
    with form_col3:
        archetype_choice = st.selectbox(
            "Archetype profile",
            options=list(PRESET_PROFILES) + ["Custom Profile"],
        )

    metric_options = supported_metric_options()
    if archetype_choice == "Custom Profile":
        custom_profile_name = st.text_input(
            "Custom profile name",
            value="Agency Custom Archetype",
        )
        selected_metrics = st.multiselect(
            "Metrics to include",
            options=list(metric_options),
            default=["assists_per_40", "points_per_40"],
            format_func=lambda metric_id: metric_options[metric_id]["label"],
        )
        default_weights = {metric_id: 100 for metric_id in selected_metrics}
        profile_name = custom_profile_name.strip() or "Custom Archetype"
    else:
        preset = PRESET_PROFILES[archetype_choice]
        selected_metrics = list(preset["weights"])
        default_weights = dict(preset["weights"])
        profile_name = archetype_choice
        st.caption(preset["description"])

    st.markdown("**Adjust metric importance**")
    weight_columns = st.columns(2)
    metric_weights = {}
    for index, metric_id in enumerate(selected_metrics):
        with weight_columns[index % 2]:
            metric_weights[metric_id] = st.slider(
                metric_options[metric_id]["label"],
                min_value=0,
                max_value=100,
                value=int(default_weights.get(metric_id, 0)),
                step=5,
                key=f"archetype_weight_{metric_id}",
            )

    settings_col1, settings_col2, settings_col3 = st.columns(3)
    with settings_col1:
        minimum_sample = st.number_input(
            "Minimum played games per metric",
            min_value=1,
            max_value=30,
            value=5,
            step=1,
        )
    with settings_col2:
        minimum_coverage = st.slider(
            "Minimum metric coverage",
            min_value=0.0,
            max_value=1.0,
            value=0.5,
            step=0.05,
        )
    with settings_col3:
        shrinkage_games = st.number_input(
            "Reliability shrinkage games",
            min_value=1,
            max_value=30,
            value=10,
            step=1,
        )

    run_archetype_evaluation = st.form_submit_button(
        "Evaluate archetype fit",
        type="primary",
    )

if run_archetype_evaluation:
    try:
        if not metric_weights or not any(weight > 0 for weight in metric_weights.values()):
            raise ValueError("Set a positive weight for at least one metric.")

        profile = build_archetype_profile(
            profile_name,
            metric_weights=metric_weights,
        )

        database_path = Path(DEFAULT_DB_PATH).resolve()
        enrichment_path = Path(DEFAULT_ENRICHMENT_PATH).resolve()
        if not database_path.exists():
            raise FileNotFoundError(
                f"Unified scouting database not found: {database_path}"
            )
        if not enrichment_path.exists():
            raise FileNotFoundError(
                f"Opponent-enriched game data not found: {enrichment_path}"
            )

        with st.spinner(
            "Building season-wide player features and evaluating the archetype. "
            "The first run for a season may take a few minutes."
        ):
            feature_dataset = _cached_archetype_dataset(
                selected_season,
                cutoff.isoformat(),
                str(database_path),
                # The live collector updates snapshots frequently. Bucket the
                # DB mtime into five-minute windows to avoid cache churn on
                # every polling write while still refreshing completed data.
                database_path.stat().st_mtime_ns // 300_000_000_000,
                str(enrichment_path),
                enrichment_path.stat().st_mtime_ns,
            )
            ranking = evaluate_profile(
                feature_dataset,
                profile,
                minimum_coverage=minimum_coverage,
                minimum_reliability=0.0,
                min_sample=int(minimum_sample),
                shrinkage_games=int(shrinkage_games),
            )

        selected_player_id = str(player_id)
        if not any(
            str(item["player_id"]) == selected_player_id
            for item in ranking["all_results"]
        ):
            st.warning(
                "This player has no completed game records in the selected "
                "season and cutoff window."
            )
        else:
            archetype_report = generate_player_report(
                selected_player_id,
                ranking,
                metric_descriptions={
                    metric_id: definition["label"]
                    for metric_id, definition in METRIC_REGISTRY.items()
                },
            )
            st.subheader(archetype_report["archetype"])
            st.caption(
                f"Season: {selected_season} | Cutoff: {cutoff.isoformat()} | "
                f"Season comparison population: {ranking['players_evaluated']:,} players"
            )

            result_columns = st.columns(5)
            with result_columns[0]:
                fit_value = archetype_report["fit_score"]
                st.metric(
                    "Archetype fit",
                    f"{fit_value:.1f}/100" if isinstance(fit_value, (int, float)) else "N/A",
                )
            with result_columns[1]:
                rank_value = archetype_report["rank"]
                st.metric(
                    "D-I rank",
                    f"#{rank_value}" if rank_value is not None else "Not ranked",
                )
            with result_columns[2]:
                st.metric("Data coverage", _percent(archetype_report["coverage"]))
            with result_columns[3]:
                st.metric(
                    archetype_report.get("sample_reliability_label", "Sample reliability"),
                    _percent(archetype_report["sample_reliability"]),
                )
            with result_columns[4]:
                st.metric(
                    "Opponent rating coverage",
                    _percent(archetype_report["opponent_rating_coverage"]),
                )

            st.write(f"**Verdict:** {archetype_report['verdict']}")
            if not archetype_report["eligible"]:
                st.warning(
                    "This player is not eligible for ranking under the selected "
                    "sample and coverage requirements: "
                    + ", ".join(archetype_report["exclusion_reasons"])
                )

            player_result = next(
                item for item in ranking["all_results"]
                if str(item["player_id"]) == selected_player_id
            )
            evidence_rows = []

            if ranking.get("evaluator") == "three_and_d_wing":
                raw = player_result.get("raw_metrics", {})
                percentiles = player_result.get("percentiles", {})
                cfg = ranking.get("config", {})
                metric_specs = (
                    ("three_point_percentage", "3P%", "three_point_percentage", "three_point_percentage", "shooting_weights", "three_point_percentage", "three_point_attempts"),
                    ("three_pointers_attempted", "3PA volume (scored as 3PA/40)", "three_point_attempts", "three_point_attempts_per_40", "shooting_weights", "three_point_attempts_per_40", "three_point_attempts"),
                    ("free_throw_percentage", "FT%", "free_throw_percentage", "free_throw_percentage", "shooting_weights", "free_throw_percentage", "free_throw_attempts"),
                    ("steals", "Steals per 40", "steals_per_40", "steals_per_40", "defensive_activity_weights", "steals_per_40", None),
                    ("defensive_rebounds", "Defensive rebounds per 40", "defensive_rebounds_per_40", "defensive_rebounds_per_40", "defensive_activity_weights", "defensive_rebounds_per_40", None),
                    ("blocks", "Blocks per 40", "blocks_per_40", "blocks_per_40", "defensive_activity_weights", "blocks_per_40", None),
                    ("personal_fouls", "Personal fouls per 40", "fouls_per_40", "fouls_per_40", "defensive_activity_weights", "fouls_per_40", None),
                    ("turnovers", "Turnovers per 40", "turnovers_per_40", "turnovers_per_40", "ball_security_weights", "turnovers_per_40", None),
                    ("assist_to_turnover_ratio", "Assist-to-turnover ratio", "assist_to_turnover_ratio", "assist_to_turnover_ratio", "ball_security_weights", "assist_to_turnover_ratio", None),
                )

                for metric_id, label, raw_key, pct_key, group_key, weight_key, attempts_key in metric_specs:
                    weight = cfg.get(group_key, {}).get(weight_key, 0)
                    if not weight:
                        continue
                    value = raw.get(raw_key)
                    percentile = percentiles.get(pct_key)
                    reliability = (
                        player_result.get("shooting_reliability")
                        if metric_id == "three_point_percentage"
                        else player_result.get("free_throw_reliability")
                        if metric_id == "free_throw_percentage"
                        else None
                    )
                    category_name = {
                        "shooting_weights": "shooting",
                        "defensive_activity_weights": "defensive_activity",
                        "ball_security_weights": "ball_security",
                    }[group_key]

                    overall_weights = cfg.get("overall_weights", {})
                    category_scores = {
                        "shooting": player_result.get("shooting_score"),
                        "defensive_activity": player_result.get("defensive_activity_score"),
                        "ball_security": player_result.get("ball_security_score"),
                    }

                    available_category_weight = sum(
                        float(overall_weights.get(name, 0) or 0)
                        for name, score in category_scores.items()
                        if score is not None
                    )
                    effective_category_weight = (
                        float(overall_weights.get(category_name, 0) or 0)
                        / available_category_weight
                        if available_category_weight > 0
                        and category_scores.get(category_name) is not None
                        else 0.0
                    )

                    available_metric_weight = sum(
                        float(cfg.get(spec[4], {}).get(spec[5], 0) or 0)
                        for spec in metric_specs
                        if spec[4] == group_key
                        and percentiles.get(spec[3]) is not None
                    )

                    adjusted_percentile = (
                        50 + (float(percentile) - 50) * float(reliability)
                        if percentile is not None
                        and metric_id in ("three_point_percentage", "free_throw_percentage")
                        and reliability is not None
                        else float(percentile) if percentile is not None else None
                    )

                    category_contribution = (
                        adjusted_percentile * float(weight) / available_metric_weight
                        if adjusted_percentile is not None
                        and available_metric_weight > 0
                        else None
                    )
                    overall_contribution = (
                        category_contribution * effective_category_weight
                        if category_contribution is not None else None
                    )

                    evidence_rows.append({
                        "Metric": label,
                        "Raw value": value,
                        "Percentile": percentile,
"Games": player_result.get("games_played"),
                        "Sample reliability": reliability,
                        "Configured category weight (%)": round(
                            float(overall_weights.get(category_name, 0) or 0) * 100, 2
                        ),
                        "Effective category weight (%)": round(
                            effective_category_weight * 100, 2
                        ),
                        "Metric weight within category (%)": round(
                            float(weight) * 100, 2
                        ),
                        "Scoring direction": (
                            "Lower raw value is better"
                            if metric_id in ("personal_fouls", "turnovers")
                            else "Higher raw value is better"
                        ),
                        "Category contribution (points)": (
                            round(category_contribution, 2)
                            if category_contribution is not None else None
                        ),
                        "Overall contribution (points)": (
                            round(overall_contribution, 2)
                            if overall_contribution is not None else None
                        ),
                        "Status": "AVAILABLE" if value is not None and percentile is not None else "MISSING",
                    })
            else:
                scoring_metrics = {
                    item["metric_id"]: item
                    for item in player_result["scoring_evidence"]["metric_evidence"]
                }
                for metric_id, evidence in player_result["metric_evidence"].items():
                    scoring = scoring_metrics.get(metric_id, {})
                    evidence_rows.append({
                        "Metric": metric_options.get(metric_id, {}).get("label", metric_id),
                        "Raw value": evidence.get("raw_value"),
                        "Percentile": evidence.get("percentile"),
                        "Fit contribution": scoring.get("score"),
                        "Games": evidence.get("sample_size"),
                        "Sample reliability": evidence.get("sample_reliability"),
                        "Mean opponent difficulty": evidence.get("opponent_difficulty"),
                        "Coverage-adjusted opponent difficulty": evidence.get("coverage_adjusted_opponent_difficulty"),
                        "Opponent rating coverage": evidence.get("opponent_difficulty_coverage"),
                        "Evidence confidence index": evidence.get("evidence_confidence_index"),
                        "Status": evidence.get("status"),
                    })

            evidence_df = pd.DataFrame(evidence_rows)
            for column in (
                "Sample reliability",
                "Mean opponent difficulty",
                "Coverage-adjusted opponent difficulty",
                "Opponent rating coverage",
                "Evidence confidence index",
            ):
                if column in evidence_df:
                    evidence_df[column] = evidence_df[column].map(
                        lambda value: round(value, 3)
                        if isinstance(value, (int, float)) else value
                    )
            if ranking.get("evaluator") == "three_and_d_wing":
                st.subheader("Defensive film assessment")
                st.warning(
                    "DEFENSIVE FIT NOT VERIFIED: box-score activity cannot establish "
                    "perimeter defense. Film review is recommended before a final 3-and-D classification."
                )
                st.markdown(
                    "- **On-ball containment:** Can the player stay in front of guards and wings?\n"
                    "- **Screen navigation:** Can the player fight through screens and recover?\n"
                    "- **Closeouts:** Are closeouts controlled and effective?\n"
                    "- **Off-ball defense:** Does the player rotate, help and recover correctly?\n"
                    "- **Switching versatility:** Can the player defend multiple perimeter positions?"
                )
                st.caption(
                    "Statistical fit and defensive activity are not proof of verified perimeter-defense ability."
                )

            st.subheader("Metric-level evidence")
            st.caption(
                "Metric weight is the configured share within its category. "
                "Category contribution uses the evaluator's direction-adjusted percentile, applies shooting-percentage sample reliability where appropriate, and multiplies by the configured metric weight."
            )

            st.dataframe(evidence_df, use_container_width=True, hide_index=True)

            st.subheader("Film questions")
            for question in archetype_report["film_questions"]:
                st.markdown(f"- {question}")

            with st.expander("Method and interpretation"):
                st.write(ranking["evidence_confidence_method"])
                for limitation in archetype_report["limitations"]:
                    st.caption(limitation)
                if ranking.get("evaluator") != "three_and_d_wing":
                    st.caption(
                        "Opponent difficulty affects the evidence-confidence index, "
                        "not the raw statistical values, archetype fit score, or "
                        "sample reliability. The confidence index is not a calibrated probability."
                    )

    except Exception as exc:
        st.error(f"Archetype evaluation failed: {exc}")
