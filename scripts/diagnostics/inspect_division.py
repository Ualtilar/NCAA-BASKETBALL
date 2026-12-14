
import requests

BASE_URL = (
    "https://site.api.espn.com/apis/site/v2/sports/"
    "basketball/mens-college-basketball"
)

team_ids = {
    "Illinois": "356",
    "New Haven": "2441",
    "Columbia": "171",
    "Duke": "150",
}

for name, team_id in team_ids.items():

    url = f"{BASE_URL}/teams/{team_id}"

    response = requests.get(url, timeout=20)
    response.raise_for_status()

    data = response.json()

    team = data.get("team", data)

    print("\n" + "=" * 50)
    print("TEAM:", name)
    print("NAME:", team.get("displayName"))
    print("ID:", team.get("id"))
    print("GROUPS:", team.get("groups"))
    print("CONFERENCE:", team.get("groups"))
    print("RECORD:", team.get("record"))

    print("AVAILABLE TEAM FIELDS:")
    print(list(team.keys()))
