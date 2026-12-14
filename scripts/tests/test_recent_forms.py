
from analytics.prospect_detection import calculate_recent_form


def make_game(points, rebounds=5, assists=2, fga=10, fta=2,
              three_pm=2, three_pa=5, dnp=False, minutes=30):
    return {
        "points": points,
        "rebounds": rebounds,
        "assists": assists,
        "fga": fga,
        "fta": fta,
        "three_pm": three_pm,
        "three_pa": three_pa,
        "did_not_play": dnp,
        "minutes": minutes
    }


# Test 1: Fewer than five games
games = [make_game(10) for _ in range(2)]
result = calculate_recent_form(games)

assert result["status"] == "Insufficient Sample"
assert result["games_available"] == 2
print("PASS: Insufficient sample")


# Test 2: Five to nine games
games = [make_game(10) for _ in range(7)]
result = calculate_recent_form(games)

assert result["status"] == "Recent Sample Only"
assert result["games_available"] == 7
assert result["recent"]["ppg"] == 10
assert result["previous"] is None
print("PASS: Recent sample only")


# Test 3: Ten games, latest five outperform previous five
games = (
    [make_game(10) for _ in range(5)]
    + [make_game(20) for _ in range(5)]
)

result = calculate_recent_form(games)

assert result["status"] == "Comparison Available"
assert result["previous"]["ppg"] == 10
assert result["recent"]["ppg"] == 20
assert result["changes"]["ppg"] == 10
print("PASS: Five-game comparison")


# Test 4: DNPs must not count
games = (
    [make_game(10) for _ in range(5)]
    + [make_game(0, dnp=True, minutes=0)]
)

result = calculate_recent_form(games)

assert result["games_available"] == 5
assert result["status"] == "Recent Sample Only"
print("PASS: DNP exclusion")


print("\nALL RECENT FORM TESTS PASSED")
