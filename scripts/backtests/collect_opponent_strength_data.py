from pathlib import Path
import json
import sqlite3
import requests
import time
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
OUT = DATA / "backtest"

CONFIG = OUT / "config.json"
DB = DATA / "unified_scouting.db"
MANIFEST = DATA / "six_season_game_manifest.json"
D1 = DATA / "division_one_teams.json"

GAMES = OUT / "games.jsonl"
EXCLUDED = OUT / "excluded_games.jsonl"
ERRORS = OUT / "errors.jsonl"
CHECKPOINT = OUT / "checkpoint.json"

EXPECTED = 30048
API = "https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/summary"


def now():
    return datetime.now(timezone.utc).isoformat()


def append_jsonl(path, record):
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
        f.flush()


def read_ids(path):
    if not path.exists():
        return set()
    ids = set()
    with path.open(encoding="utf-8") as f:
        for line in f:
            try:
                ids.add(str(json.loads(line)["game_id"]))
            except Exception:
                pass
    return ids


def checkpoint(processed, successful, excluded, errors, total):
    payload = {
        "schema_version": "1.0.0",
        "updated_at": now(),
        "total_candidates": total,
        "processed": processed,
        "successful": successful,
        "excluded": excluded,
        "errors": errors,
        "remaining": total - processed,
    }
    CHECKPOINT.write_text(
        json.dumps(payload, indent=2),
        encoding="utf-8"
    )


def parse_attempts(stats, name):
    matches = [s for s in stats if s.get("name") == name]
    if len(matches) != 1:
        raise ValueError(f"Missing or duplicate statistic: {name}")
    made, attempted = map(int, matches[0]["displayValue"].split("-"))
    if made < 0 or attempted < made:
        raise ValueError(f"Invalid statistic: {name}")
    return made, attempted


def integer_stat(stats, names):
    matches = [s for s in stats if s.get("name") in names]
    if not matches:
        raise ValueError(f"Missing statistic: {names}")
    matches.sort(key=lambda s: s["name"] != "totalTurnovers")
    return int(matches[0]["displayValue"].replace(",", ""))


def extract_team_stats(box):
    stats = box.get("statistics") or []
    if not isinstance(stats, list):
        raise ValueError("Invalid team statistics structure")

    fg_m, fg_a = parse_attempts(stats, "fieldGoalsMade-fieldGoalsAttempted")
    three_m, three_a = parse_attempts(
        stats, "threePointFieldGoalsMade-threePointFieldGoalsAttempted"
    )
    ft_m, ft_a = parse_attempts(stats, "freeThrowsMade-freeThrowsAttempted")

    return {
        "field_goals_made": fg_m,
        "field_goals_attempted": fg_a,
        "three_pointers_made": three_m,
        "three_pointers_attempted": three_a,
        "free_throws_made": ft_m,
        "free_throws_attempted": ft_a,
        "offensive_rebounds": integer_stat(stats, {"offensiveRebounds"}),
        "total_rebounds": integer_stat(stats, {"totalRebounds"}),
        "total_turnovers": integer_stat(stats, {"totalTurnovers", "turnovers"}),
    }


def load_candidates():
    d1 = set(map(str, json.loads(D1.read_text(encoding="utf-8-sig"))))
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8-sig"))
    manifest_games = {str(g["game_id"]): g for g in manifest["games"]}

    ranges = [
        (s["season"], s["start"], s["end"])
        for s in manifest["seasons"]
    ]
    # Include validated DB-only games after the manifest cutoff.
    ranges[-1] = (ranges[-1][0], ranges[-1][1], "2027-05-31")

    con = sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True)
    try:
        rows = con.execute("""
            SELECT g.game_id, g.game_date, g.status, g.completed, p.espn_team_id
            FROM games g
            JOIN player_game_stats p ON p.game_id = g.game_id
            WHERE g.completed = 1
              AND LOWER(g.status) = 'post'
              AND p.espn_team_id IS NOT NULL
        """).fetchall()
    finally:
        con.close()

    grouped = {}
    for gid, date, status, completed, tid in rows:
        gid = str(gid)
        grouped.setdefault(gid, {
            "game_date": date,
            "team_ids": set()
        })
        grouped[gid]["team_ids"].add(str(tid))

    candidates = []
    for gid, item in grouped.items():
        ids = sorted(item["team_ids"] & d1)
        if len(ids) != 2:
            continue

        manifest_game = manifest_games.get(gid)
        date = item["game_date"]
        season = manifest_game.get("season") if manifest_game else None

        if season is None:
            dt = datetime.fromisoformat(date.replace("Z", "+00:00"))
            for s, start, end in ranges:
                a = datetime.fromisoformat(start.replace("Z", "+00:00"))
                b = datetime.fromisoformat(end.replace("Z", "+00:00"))
                if a.tzinfo is None:
                    a = a.replace(tzinfo=dt.tzinfo)
                if b.tzinfo is None:
                    b = b.replace(tzinfo=dt.tzinfo)
                if a <= dt <= b:
                    season = s
                    break

        if season is None:
            raise RuntimeError(f"No season found for game {gid}")

        candidates.append({
            "game_id": gid,
            "game_date": date,
            "season": season,
            "expected_d1_team_ids": ids,
        })

    candidates.sort(key=lambda x: (x["game_date"] or "", x["game_id"]))

    manifest_count = sum(x["game_id"] in manifest_games for x in candidates)
    db_only_count = len(candidates) - manifest_count

    print("Candidates:", len(candidates))
    print("Manifest:", manifest_count)
    print("DB-only:", db_only_count)

    if manifest_count != 29808:
        raise RuntimeError(f"Manifest reconciliation failed: expected 29808, found {manifest_count}")
    if db_only_count < 240:
        raise RuntimeError(f"DB-only candidate count unexpectedly decreased: {db_only_count}")

    return candidates, d1


def fetch_record(session, candidate, d1):
    last_error = None
    for attempt in range(4):
        try:
            response = session.get(
                API, params={"event": candidate["game_id"]}, timeout=40
            )
            response.raise_for_status()
            data = response.json()
            break
        except Exception as exc:
            last_error = str(exc)
            if attempt == 3:
                raise RuntimeError(last_error)
            time.sleep(2 * (attempt + 1))

    competition = data["header"]["competitions"][0]
    competitors = competition.get("competitors") or []
    if len(competitors) != 2:
        raise ValueError("Expected two competitors")

    teams = []
    for c in competitors:
        team = c.get("team") or {}
        tid = str(c.get("id") or team.get("id") or "")
        if tid not in d1:
            raise ValueError(f"Non-D-I competitor: {tid}")
        if c.get("score") is None:
            raise ValueError(f"Missing score for {tid}")

        teams.append({
            "team_id": tid,
            "team_name": team.get("displayName"),
            "home_away": c.get("homeAway"),
            "points": int(c["score"]),
        })

    if len({t["team_id"] for t in teams}) != 2:
        raise ValueError("Duplicate competitor IDs")
    if set(t["team_id"] for t in teams) != set(candidate["expected_d1_team_ids"]):
        raise ValueError("Database and ESPN team IDs do not match")

    boxes = (data.get("boxscore") or {}).get("teams") or []
    box_by_id = {
        str((b.get("team") or {}).get("id")): b for b in boxes
    }

    for team in teams:
        box = box_by_id.get(team["team_id"])
        if box is None:
            raise ValueError(f"Missing box score for {team['team_id']}")
        team["statistics"] = extract_team_stats(box)

    status = competition.get("status", {}).get("type", {}).get("name")
    if status != "STATUS_FINAL":
        raise ValueError(f"Non-final ESPN status: {status}")

    date = competition.get("date")
    if not date:
        raise ValueError("Missing ESPN date")

    return {
        "game_id": candidate["game_id"],
        "season": candidate["season"],
        "game_date": date,
        "espn_status": status,
        "neutral_site": competition.get("neutralSite"),
        "teams": teams,
        "source": "ESPN summary API",
        "retrieved_at": now(),
        "schema_version": "1.0.0",
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)

    config = json.loads(CONFIG.read_text(encoding="utf-8-sig"))
    if config.get("production_database_write") is not False:
        raise RuntimeError("Production DB write safeguard failed")

    candidates, d1 = load_candidates()

    success_ids = read_ids(GAMES)
    excluded_ids = read_ids(EXCLUDED)
    error_ids = read_ids(ERRORS)
    done = success_ids | excluded_ids

    successful = len(success_ids)
    excluded = len(excluded_ids)
    errors = len(error_ids)
    total = len(candidates)

    print("Already successful:", successful)
    print("Already excluded:", excluded)
    print("Previously recorded errors:", errors)
    print("Remaining:", total - len(done))

    session = requests.Session()
    session.headers.update({"User-Agent": "NCAA-Scouting-Backtest/1.0"})

    for candidate in candidates:
        gid = candidate["game_id"]
        if gid in done:
            continue

        try:
            record = fetch_record(session, candidate, d1)
            append_jsonl(GAMES, record)
            success_ids.add(gid)
            successful += 1
        except Exception as exc:
            message = str(exc)
            if message.startswith("Non-final ESPN status:"):
                append_jsonl(EXCLUDED, {
                    "game_id": gid,
                    "season": candidate["season"],
                    "reason": message,
                    "recorded_at": now(),
                })
                excluded_ids.add(gid)
                excluded += 1
            else:
                append_jsonl(ERRORS, {
                    "game_id": gid,
                    "season": candidate["season"],
                    "error": message,
                    "recorded_at": now(),
                })
                error_ids.add(gid)
                errors += 1

        done = success_ids | excluded_ids
        checkpoint(len(done), successful, excluded, errors, total)

        if len(done) % 25 == 0:
            print(
                f"Processed {len(done)}/{total} | "
                f"success {successful} | excluded {excluded} | errors {errors}",
                flush=True,
            )

        time.sleep(0.12)

    print("\nCOLLECTION PASS COMPLETE")
    print("Candidates:", total)
    print("Successful:", successful)
    print("Excluded:", excluded)
    print("Errors:", errors)
    print("Production database modified: NO")


if __name__ == "__main__":
    main()

