METRIC_REGISTRY = {
    "points": {
        "label": "Points",
        "category": "scoring",
        "unit": "points",
        "availability": "direct",
        "source_fields": ["PTS"],
        "dependencies": [],
        "formula": "Directly observed",
        "requires_minutes": False,
    },
    "rebounds": {
        "label": "Total Rebounds",
        "category": "rebounding",
        "unit": "rebounds",
        "availability": "direct",
        "source_fields": ["REB"],
        "dependencies": [],
        "formula": "Directly observed",
        "requires_minutes": False,
    },
    "assists": {
        "label": "Assists",
        "category": "playmaking",
        "unit": "assists",
        "availability": "direct",
        "source_fields": ["AST"],
        "dependencies": [],
        "formula": "Directly observed",
        "requires_minutes": False,
    },
    "turnovers": {
        "label": "Turnovers",
        "category": "ball_security",
        "unit": "turnovers",
        "availability": "direct",
        "source_fields": ["TO"],
        "dependencies": [],
        "formula": "Directly observed",
        "requires_minutes": False,
    },
    "steals": {
        "label": "Steals",
        "category": "defense",
        "unit": "steals",
        "availability": "direct",
        "source_fields": ["STL"],
        "dependencies": [],
        "formula": "Directly observed",
        "requires_minutes": False,
    },
    "blocks": {
        "label": "Blocks",
        "category": "defense",
        "unit": "blocks",
        "availability": "direct",
        "source_fields": ["BLK"],
        "dependencies": [],
        "formula": "Directly observed",
        "requires_minutes": False,
    },
    "offensive_rebounds": {
        "label": "Offensive Rebounds",
        "category": "rebounding",
        "unit": "rebounds",
        "availability": "direct",
        "source_fields": ["OREB"],
        "dependencies": [],
        "formula": "Directly observed",
        "requires_minutes": False,
    },
    "defensive_rebounds": {
        "label": "Defensive Rebounds",
        "category": "rebounding",
        "unit": "rebounds",
        "availability": "direct",
        "source_fields": ["DREB"],
        "dependencies": [],
        "formula": "Directly observed",
        "requires_minutes": False,
    },
    "personal_fouls": {
        "label": "Personal Fouls",
        "category": "discipline",
        "unit": "fouls",
        "availability": "direct",
        "source_fields": ["PF"],
        "dependencies": [],
        "formula": "Directly observed",
        "requires_minutes": False,
    },
    "field_goals_made": {
        "label": "Field Goals Made",
        "category": "shooting",
        "unit": "shots",
        "availability": "derived",
        "source_fields": ["FG"],
        "dependencies": [],
        "formula": "Parse made-attempted split",
        "requires_minutes": False,
    },
    "field_goals_attempted": {
        "label": "Field Goals Attempted",
        "category": "shooting",
        "unit": "shots",
        "availability": "derived",
        "source_fields": ["FG"],
        "dependencies": [],
        "formula": "Parse made-attempted split",
        "requires_minutes": False,
    },
    "three_pointers_made": {
        "label": "Three Pointers Made",
        "category": "shooting",
        "unit": "shots",
        "availability": "derived",
        "source_fields": ["3PT"],
        "dependencies": [],
        "formula": "Parse made-attempted split",
        "requires_minutes": False,
    },
    "three_pointers_attempted": {
        "label": "Three Pointers Attempted",
        "category": "shooting",
        "unit": "shots",
        "availability": "derived",
        "source_fields": ["3PT"],
        "dependencies": [],
        "formula": "Parse made-attempted split",
        "requires_minutes": False,
    },
    "free_throws_made": {
        "label": "Free Throws Made",
        "category": "shooting",
        "unit": "shots",
        "availability": "derived",
        "source_fields": ["FT"],
        "dependencies": [],
        "formula": "Parse made-attempted split",
        "requires_minutes": False,
    },
    "free_throws_attempted": {
        "label": "Free Throws Attempted",
        "category": "shooting",
        "unit": "shots",
        "availability": "derived",
        "source_fields": ["FT"],
        "dependencies": [],
        "formula": "Parse made-attempted split",
        "requires_minutes": False,
    },
    "field_goal_percentage": {
        "label": "Field Goal Percentage",
        "category": "shooting",
        "unit": "percentage",
        "availability": "calculated",
        "source_fields": ["FG"],
        "dependencies": ["field_goals_made", "field_goals_attempted"],
        "formula": "FGM / FGA",
        "requires_minutes": False,
    },
    "three_point_percentage": {
        "label": "Three Point Percentage",
        "category": "shooting",
        "unit": "percentage",
        "availability": "calculated",
        "source_fields": ["3PT"],
        "dependencies": ["three_pointers_made", "three_pointers_attempted"],
        "formula": "3PM / 3PA",
        "requires_minutes": False,
    },
    "free_throw_percentage": {
        "label": "Free Throw Percentage",
        "category": "shooting",
        "unit": "percentage",
        "availability": "calculated",
        "source_fields": ["FT"],
        "dependencies": ["free_throws_made", "free_throws_attempted"],
        "formula": "FTM / FTA",
        "requires_minutes": False,
    },
    "effective_field_goal_percentage": {
        "label": "Effective Field Goal Percentage",
        "category": "shooting",
        "unit": "percentage",
        "availability": "calculated",
        "source_fields": ["FG", "3PT"],
        "dependencies": [
            "field_goals_made",
            "field_goals_attempted",
            "three_pointers_made",
        ],
        "formula": "(FGM + 0.5 * 3PM) / FGA",
        "requires_minutes": False,
    },
    "true_shooting_percentage": {
        "label": "True Shooting Percentage",
        "category": "shooting",
        "unit": "percentage",
        "availability": "calculated",
        "source_fields": ["PTS", "FG", "FT"],
        "dependencies": [
            "points",
            "field_goals_attempted",
            "free_throws_attempted",
        ],
        "formula": "PTS / (2 * (FGA + 0.44 * FTA))",
        "requires_minutes": False,
    },
    "assist_percentage": {
        "label": "Assist Percentage",
        "category": "playmaking",
        "unit": "percentage",
        "availability": "calculated",
        "source_fields": ["AST", "FGM", "MIN", "TEAM_FGM", "TEAM_MIN"],
        "dependencies": [
            "assists",
            "field_goals_made",
            "minutes",
            "team_field_goals_made",
            "team_minutes",
        ],
        "formula": (
            "100 * AST / (((MIN / (TEAM_MIN / 5)) * TEAM_FGM) - FGM); "
            "season value = total AST / total potential assists"
        ),
        "requires_minutes": True,
    },
    "minutes_per_game": {
        "label": "Minutes Per Game",
        "category": "playing_time",
        "unit": "minutes",
        "availability": "calculated",
        "source_fields": ["MIN"],
        "dependencies": ["minutes"],
        "formula": "Total minutes / games with minutes",
        "requires_minutes": False,
    },
    "assist_to_turnover_ratio": {
        "label": "Assist to Turnover Ratio",
        "category": "playmaking",
        "unit": "ratio",
        "availability": "calculated",
        "source_fields": ["AST", "TO"],
        "dependencies": ["assists", "turnovers"],
        "formula": "AST / TO; undefined when TO is zero",
        "requires_minutes": False,
    },
    "points_per_40": {
        "label": "Points Per 40 Minutes",
        "category": "scoring",
        "unit": "points_per_40",
        "availability": "calculated",
        "source_fields": ["PTS", "MIN"],
        "dependencies": ["points", "minutes"],
        "formula": "PTS * 40 / MIN",
        "requires_minutes": True,
    },
    "rebounds_per_40": {
        "label": "Rebounds Per 40 Minutes",
        "category": "rebounding",
        "unit": "rebounds_per_40",
        "availability": "calculated",
        "source_fields": ["REB", "MIN"],
        "dependencies": ["rebounds", "minutes"],
        "formula": "REB * 40 / MIN",
        "requires_minutes": True,
    },
    "assists_per_40": {
        "label": "Assists Per 40 Minutes",
        "category": "playmaking",
        "unit": "assists_per_40",
        "availability": "calculated",
        "source_fields": ["AST", "MIN"],
        "dependencies": ["assists", "minutes"],
        "formula": "AST * 40 / MIN",
        "requires_minutes": True,
    },
    "turnovers_per_40": {
        "label": "Turnovers Per 40 Minutes",
        "category": "ball_security",
        "unit": "turnovers_per_40",
        "availability": "calculated",
        "source_fields": ["TO", "MIN"],
        "dependencies": ["turnovers", "minutes"],
        "formula": "TO * 40 / MIN",
        "requires_minutes": True,
    },
    "steals_per_40": {
        "label": "Steals Per 40 Minutes",
        "category": "defense",
        "unit": "steals_per_40",
        "availability": "calculated",
        "source_fields": ["STL", "MIN"],
        "dependencies": ["steals", "minutes"],
        "formula": "STL * 40 / MIN",
        "requires_minutes": True,
    },
    "blocks_per_40": {
        "label": "Blocks Per 40 Minutes",
        "category": "defense",
        "unit": "blocks_per_40",
        "availability": "calculated",
        "source_fields": ["BLK", "MIN"],
        "dependencies": ["blocks", "minutes"],
        "formula": "BLK * 40 / MIN",
        "requires_minutes": True,
    },
    "defensive_rebounds_per_40": {
        "label": "Defensive Rebounds Per 40 Minutes",
        "category": "rebounding",
        "unit": "defensive_rebounds_per_40",
        "availability": "calculated",
        "source_fields": ["DREB", "MIN"],
        "dependencies": ["defensive_rebounds", "minutes"],
        "formula": "DREB * 40 / MIN",
        "requires_minutes": True,
    },
    "usage_percentage": {
        "label": "Usage Percentage",
        "category": "role",
        "unit": "percentage",
        "availability": "enrichment_required",
        "source_fields": ["FGA", "FTA", "TO", "team statistics", "MIN"],
        "dependencies": [
            "field_goals_attempted",
            "free_throws_attempted",
            "turnovers",
            "team possessions context",
            "team minutes",
        ],
        "formula": "Conventional usage formula requires team context",
        "requires_minutes": True,
    },
    "offensive_rebound_percentage": {
        "label": "Offensive Rebound Percentage",
        "category": "rebounding",
        "unit": "percentage",
        "availability": "enrichment_required",
        "source_fields": ["OREB", "team and opponent rebounds"],
        "dependencies": ["offensive_rebounds", "rebound opportunities"],
        "formula": "Requires team and opponent rebound opportunities",
        "requires_minutes": True,
    },
    "defensive_rebound_percentage": {
        "label": "Defensive Rebound Percentage",
        "category": "rebounding",
        "unit": "percentage",
        "availability": "enrichment_required",
        "source_fields": ["DREB", "team and opponent rebounds"],
        "dependencies": ["defensive_rebounds", "rebound opportunities"],
        "formula": "Requires team and opponent rebound opportunities",
        "requires_minutes": True,
    },
    "defensive_impact": {
        "label": "Defensive Impact",
        "category": "defense",
        "unit": "composite",
        "availability": "unsupported",
        "source_fields": [],
        "dependencies": [
            "opponent shot context",
            "matchup assignments",
            "on-off data",
        ],
        "formula": "Cannot be reliably measured from current box scores",
        "requires_minutes": False,
    },
}


# Default scoring direction is part of the metric definition, not a UI guess.
# Lower values are preferable for these two discipline/possession-cost metrics.
for _metric_id, _definition in METRIC_REGISTRY.items():
    _definition.setdefault(
        "default_direction",
        "lower" if _metric_id in {"turnovers", "turnovers_per_40", "personal_fouls"} else "higher",
    )


def get_metric(metric_id):
    """Return a metric definition or None."""
    return METRIC_REGISTRY.get(metric_id)


def get_metrics_by_availability(availability):
    """Return metric definitions matching an availability class."""
    return {
        metric_id: definition
        for metric_id, definition in METRIC_REGISTRY.items()
        if definition["availability"] == availability
    }


def validate_registry():
    """Check registry structure and dependency references."""
    allowed = {
        "direct",
        "derived",
        "calculated",
        "enrichment_required",
        "unsupported",
    }

    for metric_id, definition in METRIC_REGISTRY.items():
        assert definition["availability"] in allowed, metric_id
        assert definition["category"]
        assert definition["unit"]
        assert isinstance(definition["source_fields"], list)
        assert isinstance(definition["dependencies"], list)
        assert "formula" in definition
        assert "requires_minutes" in definition
        assert definition.get("default_direction") in {"higher", "lower", "target"}

    return True

