import json
import urllib.request
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE_DIR))

from collectors.game_data import extract_players



GAME_ID = "401927393"

PLAYER_IDS = {
    "4683629", "5175356", "5177359", "5458223",
    "5472047", "5472049", "5472060", "5472061",
    "5472062", "5472068",
}

URL = (
    "https://site.api.espn.com/apis/site/v2/"
    "sports/basketball/mens-college-basketball/"
    f"summary?event={GAME_ID}"
)

request = urllib.request.Request(
    URL,
    headers={"User-Agent": "Mozilla/5.0"}
)

with urllib.request.urlopen(request, timeout=30) as response:
    data = json.loads(response.read().decode("utf-8"))

players = extract_players(data, GAME_ID)

print("\nEXTRACT_PLAYERS TEST")
print("=" * 50)

for player in players:
    if str(player.get("player_id")) in PLAYER_IDS:
        print(
            player.get("player"),
            "| ID:", player.get("player_id"),
            "| DNP:", repr(player.get("did_not_play")),
            "| MIN:", player.get("MIN"),
        )
