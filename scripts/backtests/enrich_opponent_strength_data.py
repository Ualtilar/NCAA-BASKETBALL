from pathlib import Path
import importlib.util
import json
import time
import requests

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "backtest"
SOURCE = OUT / "games.jsonl"
ENRICHED = OUT / "games_enriched.jsonl"
ERRORS = OUT / "enrichment_errors.jsonl"
CHECKPOINT = OUT / "enrichment_checkpoint.json"

COLLECTOR = ROOT / "scripts" / "backtests" / "collect_opponent_strength_data.py"

spec = importlib.util.spec_from_file_location("collector", COLLECTOR)
collector = importlib.util.module_from_spec(spec)
spec.loader.exec_module(collector)

def load_jsonl(path):
    records = {}
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                gid = str(r["game_id"])
                if gid in records:
                    raise RuntimeError(f"Duplicate source game: {gid}")
                records[gid] = r
    return records

def append(path, record):
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
        f.flush()

def main():
    original = load_jsonl(SOURCE)
    existing = load_jsonl(ENRICHED) if ENRICHED.exists() else {}

    d1 = set(map(
        str,
        json.loads(collector.D1.read_text(encoding="utf-8-sig"))
    ))

    candidate_by_id = {}
    for gid, record in original.items():
        team_ids = [str(t["team_id"]) for t in record["teams"]]

        if len(team_ids) != 2 or len(set(team_ids)) != 2:
            raise RuntimeError(f"Invalid original team IDs: {gid}")

        if not set(team_ids).issubset(d1):
            raise RuntimeError(f"Non-D-I team in original record: {gid}")

        candidate_by_id[gid] = {
            "game_id": gid,
            "season": record["season"],
            "game_date": record["game_date"],
            "expected_d1_team_ids": team_ids,
        }

    if set(existing) - set(original):
        raise RuntimeError("Enriched file contains unknown game IDs")

    session = requests.Session()
    session.headers.update({"User-Agent": "NCAA-Scouting-Backtest/1.0"})

    success = len(existing)
    errors = 0
    total = len(original)

    print("SOURCE RECORDS:", total)
    print("ALREADY ENRICHED:", success)
    print("REMAINING:", total - success)

    for gid, old in original.items():
        if gid in existing:
            continue

        try:
            new = collector.fetch_record(session, candidate_by_id[gid], d1)

            old_ids = {str(t["team_id"]) for t in old["teams"]}
            new_ids = {str(t["team_id"]) for t in new["teams"]}

            if old_ids != new_ids:
                raise ValueError("Team identity mismatch")

            old_scores = {str(t["team_id"]): int(t["points"]) for t in old["teams"]}
            new_scores = {str(t["team_id"]): int(t["points"]) for t in new["teams"]}

            if old_scores != new_scores:
                raise ValueError("Official scores changed since original collection")

            if old["season"] != new["season"]:
                raise ValueError("Season mismatch")

            append(ENRICHED, new)
            existing[gid] = new
            success += 1

        except Exception as exc:
            append(ERRORS, {
                "game_id": gid,
                "error": str(exc),
                "recorded_at": collector.now()
            })
            errors += 1

        processed = success + errors
        if processed % 100 == 0:
            CHECKPOINT.write_text(json.dumps({
                "total": total,
                "successful": success,
                "errors": errors,
                "remaining": total - processed,
                "updated_at": collector.now()
            }, indent=2), encoding="utf-8")
            print(f"PROCESSED {processed}/{total} | success {success} | errors {errors}")

        time.sleep(0.12)

    CHECKPOINT.write_text(json.dumps({
        "total": total,
        "successful": success,
        "errors": errors,
        "remaining": total - success - errors,
        "updated_at": collector.now()
    }, indent=2), encoding="utf-8")

    print("\nENRICHMENT PASS COMPLETE")
    print("SOURCE:", total)
    print("SUCCESSFUL:", success)
    print("ERRORS:", errors)
    print("REMAINING:", total - success - errors)

if __name__ == "__main__":
    main()
