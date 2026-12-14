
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
