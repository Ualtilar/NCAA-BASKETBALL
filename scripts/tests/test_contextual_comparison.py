
import json
import analytics.contextual_intelligence as ci


# Ten dummy games, in chronological order.
dummy_games = [
    {
        "game_id": f"DUMMY_{i}",
        "espn_team_id": "2429",
        "minutes": 30,
        "assists": 6 if i < 5 else 4,
        "turnovers": 2,
        "did_not_play": False,
    }
    for i in range(10)
]



class FakeResult:
    def __init__(self, rows):
        self.rows = rows

    def fetchall(self):
        return self.rows


class FakeConnection:
    def execute(self, query, params):
        game_id = params[0]
        game_number = int(game_id.split("_")[1])

        # Previous five: 10/20 = 50%
        # Latest five: 7/20 = 35%
        made = 10 if game_number < 5 else 7

        return FakeResult([
            {
                "player_id": "DUMMY_TEAMMATE",
                "stats_json": json.dumps({
                    "did_not_play": False,
                    "FG": f"{made}-20"
                })
            }
        ])


    def close(self):
        pass


original_game_log = ci.get_player_game_log
original_context = ci.get_player_context
original_connection = ci.get_connection

try:
    ci.get_player_game_log = lambda player_id: dummy_games

    ci.get_player_context = lambda player_id, window=5: {
        "status": "Available",
        "games_analyzed": min(window or 10, 10)
    }

    ci.get_connection = lambda: FakeConnection()

    result = ci.compare_playmaking_context("DUMMY_PLAYER")

    print("DUMMY COMPARISON RESULT")
    print(result)

    assert result["status"] == "Available"
    assert result["previous_five"]["assists_per_game"] == 6.0
    assert result["latest_five"]["assists_per_game"] == 4.0
    assert result["previous_five"]["teammate_fg_pct"] == 50.0
    assert result["latest_five"]["teammate_fg_pct"] == 35.0
    assert result["change"]["assists_per_game"] == -2.0
    assert result["change"]["teammate_fg_pct"] == -15.0

    print("\nALL TESTS PASSED")

finally:
    ci.get_player_game_log = original_game_log
    ci.get_player_context = original_context
    ci.get_connection = original_connection
