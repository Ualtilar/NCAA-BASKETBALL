"""Read-only export of the full 3-and-D Wing ranking, using the same calls as the app.

Run from the project root (needs the same DB and enrichment files the app uses):
    python export_three_and_d_cohort.py --season 2026-27
    python export_three_and_d_cohort.py --season 2026-27 --cutoff 2026-12-20 --find "Sandfort"

Writes three_and_d_export_<season>_<cutoff>.csv. Never writes to the database.
"""
import argparse
import csv
from datetime import date
from pathlib import Path

from analytics.archetype_engine.app_profiles import build_archetype_profile
from analytics.archetype_engine.data_adapter import DEFAULT_DB_PATH
from analytics.archetype_engine.opponent_context import DEFAULT_ENRICHMENT_PATH
from analytics.archetype_engine.pipeline import evaluate_profile
from analytics.archetype_engine.season_player_features import build_season_player_features

PCT_KEYS = (
    "three_point_percentage", "three_point_attempts_per_40", "free_throw_percentage",
    "steals_per_40", "defensive_rebounds_per_40", "blocks_per_40", "fouls_per_40",
    "turnovers_per_40", "assist_to_turnover_ratio",
)


def per_game(row, per40_key):
    value = row["raw_metrics"].get(per40_key)
    games = row["games_played"] or 0
    if value is None or games <= 0:
        return None
    return round(value * row["minutes"] / 40.0 / games, 2)


def export_rows(ranking):
    cfg = ranking["config"]
    rows = []
    for r in ranking["all_results"]:
        raw = r["raw_metrics"]
        games = r["games_played"] or 0
        out = {
            "rank": r["rank"], "player_id": r["player_id"], "player_name": r["player_name"],
            "position": r["position"], "eligible": r["eligible"],
            "exclusion_reasons": "|".join(r["exclusion_reasons"]),
            "fit_score": r["overall_fit_score"], "shooting_score": r["shooting_score"],
            "defense_score": r["defensive_activity_score"], "ball_security_score": r["ball_security_score"],
            "games": games, "minutes": r["minutes"],
            "3PA_total": raw.get("three_point_attempts"),
            "3PA_per_game": round(raw["three_point_attempts"] / games, 2)
            if raw.get("three_point_attempts") is not None and games else None,
            "3P_pct": raw.get("three_point_percentage"),
            "SPG": per_game(r, "steals_per_40"), "BPG": per_game(r, "blocks_per_40"),
            "TOV_pg": per_game(r, "turnovers_per_40"), "3P_reliability": r["shooting_reliability"],
        }
        for key in PCT_KEYS:
            out[f"pct_{key}"] = None if r["percentiles"].get(key) is None else round(r["percentiles"][key], 2)
        rows.append(out)
    return rows, cfg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--season", default="2026-27")
    ap.add_argument("--cutoff", default=date.today().isoformat())
    ap.add_argument("--find", default=None, help="substring of a player name to print")
    args = ap.parse_args()

    dataset = build_season_player_features(
        args.season, db_path=str(Path(DEFAULT_DB_PATH).resolve()),
        enrichment_path=str(Path(DEFAULT_ENRICHMENT_PATH).resolve()), cutoff_date=args.cutoff,
    )
    ranking = evaluate_profile(
        dataset, build_archetype_profile("3-and-D Wing"),
        minimum_coverage=0.5, minimum_reliability=0.0, min_sample=5, shrinkage_games=10,
    )
    rows, cfg = export_rows(ranking)
    path = Path(f"three_and_d_export_{args.season}_{args.cutoff}.csv")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {len(rows)} rows to {path}  (cohort of {ranking['comparison_population']} wings)")
    print("Overall weights:", {k: round(v, 4) for k, v in cfg["overall_weights"].items()})
    print("\nTop 15:")
    for r in rows[:15]:
        print(f"  #{r['rank']:<4} {str(r['player_name'])[:26]:<26} fit={r['fit_score']}  eligible={r['eligible']}")
    if args.find:
        print(f"\nMatches for '{args.find}':")
        for r in rows:
            if args.find.lower() in str(r["player_name"]).lower():
                print(f"  #{r['rank']} {r['player_name']} fit={r['fit_score']} eligible={r['eligible']} {r['exclusion_reasons']}")


if __name__ == "__main__":
    main()
