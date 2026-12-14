
import json
import sqlite3
import requests

DB_PATH = "data/historical_scouting.db"

CASES = {
    "401406797": [
        "Bryce Earle",
        "Dajour Dickens",
        "Johquin Wiley",
        "Najee Garvin",
        "Raymond Bethea Jr.",
        "Tyler Chatman",
    ],
    "401598912": [
        "Alston Andrews",
        "Caleb Surgers",
        "Cameron Stitt",
        "Corey Perkins",
        "Dean Shepherd",
        "Deywilk Tavarez",
        "Elias Walker",
        "Jevin Muniz",
        "Khyrie Staten",
        "Kyle Johnson",
        "Martaz Robinson",
        "Raymond Somerville",
        "Ricky Deadwyler III",
        "Wesley Oba",
        "Chris Daniels",
        "Cobey Harraway",
        "Devin Gordon",
        "Emmanuel Izunabor",
        "Fred Cleveland Jr.",
        "Guy Fauntleroy",
        "Josh Smith",
        "Keishon Porter",
        "Kye Dickson",
        "Po'Boigh King",
        "Terrence Crawford",
        "Timmy Adedire",
    ],
    
}
BASE_URL = (
    "https://site.api.espn.com/apis/site/v2/sports/"
    "basketball/mens-college-basketball/summary"
)

conn = sqlite3.connect(DB_PATH)

for game_id, target_names in CASES.items():
    print("\n" + "=" * 80)
    print("GAME:", game_id)
    print("=" * 80)

    response = requests.get(
        BASE_URL,
        params={"event": game_id},
        timeout=30,
    )
    response.raise_for_status()
    data = response.json()

    print("\nESPN RAW ATHLETE OBJECTS")

    for team_box in data.get("boxscore", {}).get("players", []):
        outer_team = team_box.get("team", {})

        for group in team_box.get("statistics", []):
            for entry in group.get("athletes", []):
                athlete = entry.get("athlete", {})
                name = athlete.get("displayName")

                if name not in target_names:
                    continue

                print("\nPLAYER:", name)
                print("OUTER TEAM:", outer_team.get("displayName"))
                print("OUTER TEAM ID:", outer_team.get("id"))
                print("GROUP LABEL:", group.get("name"))
                print("GROUP KEYS:", list(group.keys()))
                print("ATHLETE OBJECT:")
                print(json.dumps(athlete, indent=2))
                print("ENTRY OBJECT:")
                print(json.dumps(entry, indent=2))

    print("\nDATABASE RECORDS")

    rows = conn.execute(
        """
        SELECT
            p.player_name,
            pgs.team_name,
            pgs.espn_team_id,
            pgs.stats_json
        FROM player_game_stats pgs
        LEFT JOIN players p ON p.player_id = pgs.player_id
        WHERE pgs.game_id = ?
        ORDER BY p.player_name
        """,
        (game_id,),
    ).fetchall()

    for name, team, team_id, stats in rows:
        if name in target_names:
            print(
                name,
                "| DB team:", team,
                "| DB team ID:", team_id,
                "| Stats:", stats,
            )

conn.close()
