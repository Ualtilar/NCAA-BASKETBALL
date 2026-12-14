
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
CSV_PATH = BASE_DIR / "exports" / "player_stats.csv"

PLAYER_IDS = {
    "4683629", "5175356", "5177359", "5458223",
    "5472047", "5472049", "5472060", "5472061",
    "5472062", "5472068",
}

if not CSV_PATH.exists():
    print("CSV NOT FOUND:", CSV_PATH)
    raise SystemExit

df = pd.read_csv(CSV_PATH, dtype={"player_id": str})

print("CSV:", CSV_PATH)
print("TOTAL ROWS:", len(df))

matches = df[df["player_id"].isin(PLAYER_IDS)]

print("\nMATCHING RECORDS:", len(matches))
print("=" * 60)

for _, row in matches.iterrows():
    print(
        row.get("player"),
        "| ID:", row.get("player_id"),
        "| DNP:", repr(row.get("did_not_play")),
        "| MIN:", repr(row.get("MIN")),
        "| GAME:", row.get("game_id"),
    )

print("\nPLAYER IDS NOT FOUND:")
print(sorted(PLAYER_IDS - set(matches["player_id"])))
