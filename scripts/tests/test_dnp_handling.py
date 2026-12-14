
from analytics.statistics import calculate_game_metrics

dnp_record = {
    "player": "Test DNP",
    "did_not_play": True
}

zero_minute_record = {
    "player": "Test Zero",
    "did_not_play": False,
    "MIN": "0",
    "PTS": "0",
    "FG": "0-0",
    "3PT": "0-0",
    "FT": "0-0"
}

print("DNP TEST")
print(calculate_game_metrics(dnp_record))

print("\nZERO-MINUTE TEST")
print(calculate_game_metrics(zero_minute_record))
