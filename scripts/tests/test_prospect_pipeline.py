
from analytics.prospect_detection import detect_prospects

players = detect_prospects()

print("\nPROSPECT PIPELINE TEST")
print("=" * 55)

print("Total players:", len(players))

categories = {}

for player in players:
    category = player["category"]
    categories[category] = categories.get(category, 0) + 1

print("\nCATEGORY DISTRIBUTION")

for category, count in sorted(categories.items()):
    print(f"{category}: {count}")

print("\nTOP 10 PLAYERS")

for player in players[:10]:
    print(
        f'{player["player_name"]} | '
        f'{player["games"]} GP | '
        f'{player["ppg"]} PPG | '
        f'Score: {player["prospect_score"]} | '
        f'{player["category"]}'
    )
