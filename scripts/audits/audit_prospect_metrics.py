
from analytics.prospect_detection import detect_prospects

players = detect_prospects()

evaluated = [
    p for p in players
    if p["games"] > 0
]

metrics = [
    "ts_pct",
    "efg_pct",
    "three_pct",
    "ppg",
    "rpg",
    "apg",
    "spg",
    "bpg"
]

print("\nPROSPECT METRIC AVAILABILITY")
print("=" * 55)

print("Players with appearances:", len(evaluated))

for metric in metrics:

    available = [
        p for p in evaluated
        if p[metric] is not None
    ]

    missing = len(evaluated) - len(available)

    print(
        f"{metric:12} | "
        f"Available: {len(available):5} | "
        f"Missing: {missing:5}"
    )

print("\nPOSITION DISTRIBUTION")
print("=" * 55)

positions = {}

for p in evaluated:
    position = p["position"] or "Unknown"
    positions[position] = positions.get(position, 0) + 1

for position, count in sorted(positions.items()):
    print(f"{position:12} | {count}")
