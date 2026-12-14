
from analytics.prospect_detection import detect_prospects

players = detect_prospects()

evaluated = [
    p for p in players
    if p["games"] > 0
]

print("\nSAMPLE CONFIDENCE AUDIT")
print("=" * 55)

thresholds = [
    (0, 10),
    (10, 20),
    (20, 30),
    (30, 40),
    (40, 50),
    (50, 60),
    (60, 70),
    (70, 80),
    (80, 90),
    (90, 101)
]

for low, high in thresholds:

    selected = [
        p for p in evaluated
        if low <= p["sample_confidence"] < high
    ]

    print(
        f"{low:2}-{high:3}% | "
        f"{len(selected):5} players"
    )

print("\nGAME COUNT DISTRIBUTION")
print("=" * 55)

for games in range(1, 11):

    count = sum(
        1 for p in evaluated
        if p["games"] == games
    )

    print(f"{games:2} games | {count:5} players")

print("\nPLAYERS WITH 10+ GAMES")

for p in sorted(
    [x for x in evaluated if x["games"] >= 10],
    key=lambda x: x["prospect_score"],
    reverse=True
)[:10]:

    print(
        f'{p["player_name"]} | '
        f'{p["games"]} GP | '
        f'{p["minutes"]} MIN | '
        f'{p["prospect_score"]} score | '
        f'{p["sample_confidence"]}% confidence'
    )
