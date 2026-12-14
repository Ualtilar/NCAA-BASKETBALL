
from unittest.mock import patch

from analytics.statistics import get_rolling_trends


# Five controlled game records.
# All five are played games.
fake_games = [
    {
        "did_not_play": False,
        "minutes": 30,
        "points": 10,
        "rebounds": 4,
        "assists": 2,
        "turnovers": 1,
        "steals": 1,
        "blocks": 0,
        "fga": 8,
        "fta": 2,
    },
    {
        "did_not_play": False,
        "minutes": 32,
        "points": 20,
        "rebounds": 5,
        "assists": 4,
        "turnovers": 2,
        "steals": 2,
        "blocks": 1,
        "fga": 15,
        "fta": 4,
    },
    {
        "did_not_play": False,
        "minutes": 28,
        "points": 15,
        "rebounds": 3,
        "assists": 3,
        "turnovers": 1,
        "steals": 0,
        "blocks": 0,
        "fga": 12,
        "fta": 2,
    },
    {
        "did_not_play": False,
        "minutes": 35,
        "points": 25,
        "rebounds": 7,
        "assists": 5,
        "turnovers": 3,
        "steals": 1,
        "blocks": 2,
        "fga": 18,
        "fta": 6,
    },
    {
        "did_not_play": False,
        "minutes": 25,
        "points": 10,
        "rebounds": 6,
        "assists": 1,
        "turnovers": 0,
        "steals": 2,
        "blocks": 1,
        "fga": 7,
        "fta": 2,
    },
]


print("\nEXACTLY FIVE GAMES VERIFICATION")
print("=" * 60)

with patch(
    "analytics.statistics.get_player_game_log",
    return_value=fake_games
):
    result = get_rolling_trends("TEST_PLAYER")

# 1. Window completeness
assert result["games_in_window"] == 5
assert result["sample_complete"] is True

print("Five-game window: PASS")

# 2. Independently calculated counting-stat averages
stats = [
    "points",
    "rebounds",
    "assists",
    "turnovers",
    "steals",
    "blocks",
]

for stat in stats:
    expected = sum(game[stat] for game in fake_games) / 5
    actual = result[f"{stat}_avg"]

    assert abs(expected - actual) < 1e-10, (
        f"{stat}: expected {expected}, got {actual}"
    )

print("Counting-stat averages: PASS")

# 3. Average minutes
expected_minutes = sum(
    game["minutes"] for game in fake_games
) / 5

assert abs(
    result["average_minutes"] - expected_minutes
) < 1e-10

print("Average minutes: PASS")

# 4. Independently calculated aggregate TS%
total_points = sum(g["points"] for g in fake_games)
total_fga = sum(g["fga"] for g in fake_games)
total_fta = sum(g["fta"] for g in fake_games)

expected_ts = total_points / (
    2 * (total_fga + 0.44 * total_fta)
)

assert abs(
    result["average_ts_pct"] - expected_ts
) < 1e-10

print("Aggregate TS%: PASS")

print("\nALL FIVE-GAME TESTS PASSED")
