
from pprint import pprint
from analytics.statistics import get_rolling_trends

from analytics.statistics import (
    get_player_game_log,
    get_player_season_stats
)

player_id = "5314282"  # Ognjen Stankovic

print("=" * 60)
print("PLAYER GAME LOG")
print("=" * 60)

game_log = get_player_game_log(player_id)

print("Games returned:", len(game_log))
pprint(game_log)

print("\n" + "=" * 60)
print("PLAYER SEASON STATISTICS")
print("=" * 60)

season_stats = get_player_season_stats(player_id)
trends = get_rolling_trends(player_id, window=3)
pprint(trends)
