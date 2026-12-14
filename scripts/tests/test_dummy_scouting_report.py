
import analytics.contextual_intelligence as ci
import scouting.player_evaluation as pe

# Preserve original functions
original_evaluate = pe.evaluate_player
original_game_log = ci.get_player_game_log
original_context = ci.get_player_context
original_connection = ci.get_connection

# Dummy player profile
dummy_player = {
    "player_id": "DUMMY_001",
    "player_name": "Test Prospect",
    "position": "Guard",
    "category": "Player to Monitor",
    "prospect_score": 75,
    "sample_confidence": 80,
    "games": 10,
    "minutes": 300,
    "ppg": 15.0,
    "rpg": 4.0,
    "apg": 5.0,
    "spg": 1.5,
    "bpg": 0.5,
    "ts_pct": 0.58,
    "efg_pct": 0.54,
    "three_pct": 0.38,
    "scoring_score": 75,
    "efficiency_score": 80,
    "playmaking_score": 85,
    "rebounding_score": 60,
    "defensive_score": 65,
    "recent_form": {
        "status": "Available",
        "games_available": 10,
        "recent": {},
        "previous": {},
        "changes": {}
    }
}

# Mock the comparison output
dummy_comparison = {
    "status": "Available",
    "previous_five": {
        "games": 5,
        "assists_per_game": 6.0,
        "turnovers": 10,
        "ast_to": 3.0,
        "teammate_fgm": 50,
        "teammate_fga": 100,
        "teammate_fg_pct": 50.0
    },
    "latest_five": {
        "games": 5,
        "assists_per_game": 4.0,
        "turnovers": 10,
        "ast_to": 2.0,
        "teammate_fgm": 35,
        "teammate_fga": 100,
        "teammate_fg_pct": 35.0
    },
    "change": {
        "assists_per_game": -2.0,
        "teammate_fg_pct": -15.0
    }
}

try:
    pe.evaluate_player = lambda *args: dummy_player
    pe.compare_playmaking_context = lambda player_id: dummy_comparison

    report = pe.generate_scouting_report(
        "DUMMY_001",
        "Test Prospect",
        "Guard"
    )

    contextual = report["contextual_intelligence"]

    print("DUMMY SCOUTING REPORT")
    print("Player:", report["player"]["name"])
    print("Contextual status:", contextual["status"])
    print("Contextual alerts:", contextual["alerts"])

    assert contextual["status"] == "Available"
    assert len(contextual["alerts"]) == 1
    assert contextual["alerts"][0]["severity"] == "Review"

    print("\nALL REPORT INTEGRATION TESTS PASSED")

finally:
    pe.evaluate_player = original_evaluate
    ci.get_player_game_log = original_game_log
    ci.get_player_context = original_context
    ci.get_connection = original_connection
