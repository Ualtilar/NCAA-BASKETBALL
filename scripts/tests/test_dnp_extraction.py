
from collectors.game_data import extract_players


def make_athlete(player_id, name, did_not_play, stats=None):
    return {
        "athlete": {
            "id": str(player_id),
            "displayName": name,
            "position": {"abbreviation": "G"},
        },
        "starter": False,
        "didNotPlay": did_not_play,
        "stats": stats or [],
    }


def test_dnp_extraction():
    data = {
        "boxscore": {
            "players": [
                {
                    "team": {
                        "id": "150",
                        "displayName": "Test University",
                    },
                    "statistics": [
                        {
                            "labels": ["MIN", "PTS"],
                            "athletes": [
                                make_athlete(
                                    1, "DNP Player", True
                                ),
                                make_athlete(
                                    2, "Played Player", False, ["20", "10"]
                                ),
                                make_athlete(
                                    3, "Unknown Status Player", None
                                ),
                            ],
                        }
                    ],
                }
            ]
        }
    }

    players = extract_players(data, "TEST_GAME")

    results = {
        player["player"]: player["did_not_play"]
        for player in players
    }

    assert results["DNP Player"] is True
    assert results["Played Player"] is False
    assert results["Unknown Status Player"] is None

    print("PASS: Explicit DNP is preserved.")
    print("PASS: Explicit non-DNP is preserved.")
    print("PASS: Missing DNP status remains None.")
    print("ALL DNP EXTRACTION TESTS PASSED.")


if __name__ == "__main__":
    test_dnp_extraction()
