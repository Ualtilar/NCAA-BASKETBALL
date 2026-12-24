from analytics.archetype_engine.parser import (
    parse_number,
    parse_minutes,
    parse_shooting_split,
    classify_boxscore_record,
    parse_boxscore_record,
)


def test_numeric_parsing():
    assert parse_number("0") == 0
    assert parse_number("12") == 12
    assert parse_number("3.5") == 3.5
    assert parse_number(None) is None
    assert parse_number("-") is None


def test_shooting_parsing():
    assert parse_shooting_split("6-13") == {
        "made": 6,
        "attempted": 13,
        "percentage": 6 / 13,
    }

    assert parse_shooting_split("0-0") == {
        "made": 0,
        "attempted": 0,
        "percentage": None,
    }


def test_minutes():
    assert parse_minutes("32") == 32
    assert parse_minutes("0") == 0
    assert parse_minutes("-") is None


def test_quality_classification():
    complete = {
        "MIN": "32",
        "PTS": "12",
        "FG": "5-10",
        "didNotPlay": False,
    }

    no_minutes = {
        "MIN": "-",
        "PTS": "12",
        "FG": "5-10",
        "didNotPlay": False,
    }

    roster_only = {
        "MIN": None,
        "PTS": None,
        "FG": None,
        "didNotPlay": False,
    }

    dnp = {
        "MIN": None,
        "PTS": None,
        "didNotPlay": True,
    }

    assert classify_boxscore_record(complete) == (
        "COMPLETE_BOX_SCORE_WITH_MINUTES"
    )

    assert classify_boxscore_record(no_minutes) == (
        "BOX_SCORE_WITHOUT_MINUTES"
    )

    assert classify_boxscore_record(roster_only) == (
        "ROSTER_ONLY_FINAL_RECORD"
    )

    assert classify_boxscore_record(dnp) == "EXPLICIT_DNP"


def test_raw_values_preserved():
    record = {
        "MIN": "30",
        "PTS": "15",
        "FG": "6-12",
        "didNotPlay": False,
    }

    result = parse_boxscore_record(record)

    assert result["raw"] == record
    assert result["stats"]["PTS"] == 15
    assert result["shooting"]["FG"]["made"] == 6


def test_malformed_shooting_split_preserves_record():
    record = {
        "MIN": "30",
        "PTS": "12",
        "FG": "2-0",
        "3PT": "1-3",
        "FT": "3-4",
        "didNotPlay": False,
    }

    result = parse_boxscore_record(record)

    assert result["stats"]["PTS"] == 12
    assert result["shooting"]["FG"] == {
        "made": None,
        "attempted": None,
        "percentage": None,
    }
    assert "FG" in result["parsing_errors"]
    assert result["shooting"]["3PT"]["made"] == 1
    assert result["shooting"]["FT"]["made"] == 3
    assert result["raw"]["FG"] == "2-0"
    assert result["data_quality"] == "COMPLETE_BOX_SCORE_WITH_MINUTES"


if __name__ == "__main__":
    tests = [
        test_numeric_parsing,
        test_shooting_parsing,
        test_minutes,
        test_quality_classification,
        test_raw_values_preserved,
    ]

    for test in tests:
        test()
        print(f"PASS: {test.__name__}")

    print(f"\nALL {len(tests)} PARSER TESTS PASSED")
