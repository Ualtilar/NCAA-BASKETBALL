import re
from decimal import Decimal, InvalidOperation


CORE_STATS = (
    "PTS", "REB", "AST", "TO", "STL",
    "BLK", "OREB", "DREB", "PF",
)

SHOOTING_STATS = ("FG", "3PT", "FT")


def parse_number(value):
    """Parse a numeric ESPN value. Preserve missing values as None."""
    if value is None:
        return None

    if isinstance(value, bool):
        raise ValueError("Boolean is not a valid statistic")

    text = str(value).strip()

    if not text or text == "-":
        return None

    try:
        number = Decimal(text)
    except InvalidOperation as exc:
        raise ValueError(f"Invalid numeric value: {value!r}") from exc

    return int(number) if number == number.to_integral_value() else float(number)


def parse_minutes(value):
    """Parse minutes separately; '-' means unavailable, not zero."""
    return parse_number(value)


def parse_shooting_split(value):
    """Parse ESPN shooting strings such as '6-13'."""
    if value is None:
        return {"made": None, "attempted": None, "percentage": None}

    text = str(value).strip()
    match = re.fullmatch(r"(\d+)\s*-\s*(\d+)", text)

    if not match:
        raise ValueError(f"Invalid shooting split: {value!r}")

    made, attempted = map(int, match.groups())

    if made > attempted:
        raise ValueError(f"Made shots exceed attempts: {value!r}")

    return {
        "made": made,
        "attempted": attempted,
        "percentage": made / attempted if attempted else None,
    }


def classify_boxscore_record(record):
    """Classify a player-game record without inferring participation."""
    if record.get("didNotPlay") is True or record.get("did_not_play") is True:
        return "EXPLICIT_DNP"

    has_performance_stats = any(
        parse_number(record.get(stat)) is not None
        for stat in CORE_STATS
    )

    if not has_performance_stats:
        return "ROSTER_ONLY_FINAL_RECORD"

    if parse_minutes(record.get("MIN")) is None:
        return "BOX_SCORE_WITHOUT_MINUTES"

    return "COMPLETE_BOX_SCORE_WITH_MINUTES"


def parse_boxscore_record(record):
    """Return parsed statistics, raw source values, and quality classification."""
    raw = dict(record)
    shooting = {}
    parsing_errors = {}

    for stat in SHOOTING_STATS:
        try:
            shooting[stat] = parse_shooting_split(record.get(stat))
        except ValueError as exc:
            shooting[stat] = {
                "made": None,
                "attempted": None,
                "percentage": None,
            }
            parsing_errors[stat] = str(exc)

    parsed = {
        "minutes": parse_minutes(record.get("MIN")),
        "stats": {
            stat: parse_number(record.get(stat))
            for stat in CORE_STATS
        },
        "shooting": shooting,
        "data_quality": classify_boxscore_record(record),
        "parsing_errors": parsing_errors,
        "raw": raw,
    }

    return parsed
