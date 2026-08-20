#!/usr/bin/env python
"""Pull submission / episode / leaderboard state from Kaggle into tracking/.

Why this exists: episodes keep playing for weeks after a submission is made,
only the newest two submissions stay active, and the rating is a noisy win/loss
signal. Keeping the raw per-episode record in git is what makes it possible to
say "v3 is actually better than v2" instead of guessing from a leaderboard
number that moved overnight.

The join key between Kaggle and this repo is the git tag, which is carried in
the submission description ("sub/2026-08-21-a | short message"). The SHA is then
resolved locally from that tag, so nothing has to be transcribed by hand.

  python tools/sync_tracking.py                     # live, needs credentials
  python tools/sync_tracking.py --fixtures tests/fixtures/kaggle   # offline
"""

import argparse
import csv
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import UTC, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SUBMISSION_COLUMNS = [
    "kaggle_sub_id", "tag", "sha", "submitted_utc", "active", "status",
    "message", "lb_score", "n_episodes", "wins", "losses", "ties", "last_synced_utc",
]
EPISODE_COLUMNS = [
    "episode_id", "kaggle_sub_id", "tag", "created_utc", "end_utc",
    "our_score", "opp_score", "outcome", "opponent",
]

TAG_RE = re.compile(r"(sub/[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9]+)")


def pick(d, *names, default=None):
    """Field names in the Kaggle CLI JSON vary by version; try several."""
    for n in names:
        if isinstance(d, dict) and n in d and d[n] not in (None, ""):
            return d[n]
    return default


def run_json(args, fixtures=None, fixture_name=None):
    if fixtures:
        path = os.path.join(fixtures, f"{fixture_name}.json")
        if not os.path.exists(path):
            return []
        with open(path) as f:
            return json.load(f)
    proc = subprocess.run(args, text=True, capture_output=True)
    if proc.returncode != 0:
        raise SystemExit(f"FAIL: {' '.join(args)}\n{proc.stdout}\n{proc.stderr}")
    text = proc.stdout.strip()
    if not text:
        return []
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        raise SystemExit(f"FAIL: non-JSON output from {' '.join(args)}:\n{text[:500]}") from None


def as_list(payload):
    """The CLI returns either a bare list or {"...": [...]} depending on version."""
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for v in payload.values():
            if isinstance(v, list):
                return v
    return []


def sha_for_tag(tag):
    if not tag:
        return ""
    try:
        return subprocess.check_output(["git", "rev-list", "-n", "1", tag],
                                       cwd=ROOT, text=True, stderr=subprocess.DEVNULL).strip()
    except subprocess.CalledProcessError:
        return ""


def episode_outcome(ep, our_sub_id):
    """Win / loss / tie from our seat's perspective, tolerating field-name drift."""
    agents = pick(ep, "agents", "teams", default=[]) or []
    ours = theirs = None
    opponent = ""
    for a in agents:
        sub_id = str(pick(a, "submissionId", "submission_id", "id", default=""))
        score = pick(a, "reward", "score", "finalScore", default=None)
        if sub_id == str(our_sub_id):
            ours = score
        else:
            theirs = score
            opponent = str(pick(a, "teamName", "team_name", "submissionId", default=""))
    if ours is None or theirs is None:
        return None, None, "unknown", opponent
    if ours > theirs:
        return ours, theirs, "win", opponent
    if ours < theirs:
        return ours, theirs, "loss", opponent
    return ours, theirs, "tie", opponent


def read_existing(path, key):
    if not os.path.exists(path):
        return {}
    with open(path, newline="") as f:
        return {row[key]: row for row in csv.DictReader(f) if row.get(key)}


def write_csv(path, columns, rows, sort_key):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columns)
        w.writeheader()
        for row in sorted(rows, key=sort_key):
            w.writerow({c: row.get(c, "") for c in columns})


def fetch_leaderboard(competition, fixtures, team):
    """Whole-leaderboard download so our rank is found even when far down."""
    if fixtures:
        return as_list(run_json([], fixtures, "leaderboard"))
    with tempfile.TemporaryDirectory() as tmp:
        proc = subprocess.run(
            ["kaggle", "competitions", "leaderboard", competition, "--download", "-p", tmp, "-q"],
            text=True, capture_output=True,
        )
        if proc.returncode != 0:
            return []
        rows = []
        for name in os.listdir(tmp):
            full = os.path.join(tmp, name)
            if name.endswith(".zip"):
                import zipfile
                with zipfile.ZipFile(full) as z:
                    z.extractall(tmp)
        for name in os.listdir(tmp):
            if name.endswith(".csv"):
                with open(os.path.join(tmp, name), newline="") as f:
                    rows = list(csv.DictReader(f))
        return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--competition", default="kaggriculture")
    ap.add_argument("--team", default=os.environ.get("KAGGLE_TEAM", ""))
    ap.add_argument("--fixtures", default="", help="read saved JSON instead of calling Kaggle")
    ap.add_argument("--fail-on-error", action="store_true",
                    help="exit 2 if any submission is in an ERROR state")
    ap.add_argument("--tracking-dir", default=os.path.join(ROOT, "tracking"))
    args = ap.parse_args()
    fixtures = args.fixtures or None
    tracking = args.tracking_dir
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    subs = as_list(run_json(
        ["kaggle", "competitions", "submissions", args.competition, "--format", "json",
         "--page-size", "200"], fixtures, "submissions"))

    sub_path = os.path.join(tracking, "submissions.csv")
    ep_path = os.path.join(tracking, "episodes.csv")
    existing_subs = read_existing(sub_path, "kaggle_sub_id")
    episodes = read_existing(ep_path, "episode_id")

    rows = []
    errored = []
    for s in subs:
        sub_id = str(pick(s, "ref", "id", "submissionId", default=""))
        if not sub_id:
            continue
        message = str(pick(s, "description", "message", "fileName", default=""))
        m = TAG_RE.search(message)
        tag = m.group(1) if m else ""
        prev = existing_subs.get(sub_id, {})
        status = str(pick(s, "status", default=""))
        if status.upper() in ("ERROR", "FAILED"):
            errored.append((sub_id, message))

        eps = as_list(run_json(
            ["kaggle", "competitions", "episodes", sub_id, "--format", "json"],
            fixtures, f"episodes_{sub_id}"))
        wins = losses = ties = 0
        for ep in eps:
            ep_id = str(pick(ep, "id", "episodeId", default=""))
            if not ep_id:
                continue
            ours, theirs, outcome, opponent = episode_outcome(ep, sub_id)
            wins += outcome == "win"
            losses += outcome == "loss"
            ties += outcome == "tie"
            episodes[ep_id] = {
                "episode_id": ep_id,
                "kaggle_sub_id": sub_id,
                "tag": tag,
                "created_utc": str(pick(ep, "createTime", "created", default="")),
                "end_utc": str(pick(ep, "endTime", "ended", default="")),
                "our_score": "" if ours is None else ours,
                "opp_score": "" if theirs is None else theirs,
                "outcome": outcome,
                "opponent": opponent,
            }

        rows.append({
            "kaggle_sub_id": sub_id,
            "tag": tag or prev.get("tag", ""),
            "sha": sha_for_tag(tag) or prev.get("sha", ""),
            "submitted_utc": str(pick(s, "date", "submittedAt", default=prev.get("submitted_utc", ""))),
            "active": "",  # filled in below
            "status": status,
            "message": message,
            "lb_score": str(pick(s, "publicScore", "score", default="")),
            "n_episodes": len(eps),
            "wins": wins, "losses": losses, "ties": ties,
            "last_synced_utc": now,
        })

    # Only the newest two submissions are actually playing episodes. Getting this
    # wrong is how you silently retire your best agent.
    rows.sort(key=lambda r: (r["submitted_utc"], r["kaggle_sub_id"]), reverse=True)
    for i, r in enumerate(rows):
        r["active"] = "true" if i < 2 else "false"

    write_csv(sub_path, SUBMISSION_COLUMNS, rows,
              sort_key=lambda r: (r["submitted_utc"], r["kaggle_sub_id"]))
    write_csv(ep_path, EPISODE_COLUMNS, list(episodes.values()),
              sort_key=lambda r: (r.get("created_utc", ""), r.get("episode_id", "")))

    lb = fetch_leaderboard(args.competition, fixtures, args.team)
    lines = [f"# Leaderboard snapshot — {now}", ""]
    if lb:
        ours = None
        for i, row in enumerate(lb, start=1):
            name = str(row.get("teamName") or row.get("team_name") or "")
            if args.team and name == args.team:
                ours = (i, row)
        lines.append(f"Total teams listed: {len(lb)}")
        if ours:
            lines.append(f"**Our rank: {ours[0]}** — score {ours[1].get('score', '')}")
        elif args.team:
            lines.append(f"Team `{args.team}` not found in the downloaded leaderboard.")
        else:
            lines.append("Set KAGGLE_TEAM (or --team) to track our own rank.")
        lines += ["", "| # | team | score |", "|---:|---|---:|"]
        for i, row in enumerate(lb[:20], start=1):
            name = row.get("teamName", row.get("team_name", ""))
            lines.append(f"| {i} | {name} | {row.get('score', '')} |")
    else:
        lines.append("_Leaderboard unavailable at sync time._")
    os.makedirs(tracking, exist_ok=True)
    with open(os.path.join(tracking, "leaderboard.md"), "w") as f:
        f.write("\n".join(lines) + "\n")

    active = [r for r in rows if r["active"] == "true"]
    print(f"synced {len(rows)} submissions, {len(episodes)} episodes")
    for r in active:
        n = r["n_episodes"]
        wr = f"{r['wins'] / n:.1%}" if n else "n/a"
        print(f"  ACTIVE {r['kaggle_sub_id']} {r['tag'] or '(untagged)'} "
              f"status={r['status']} ep={n} win={wr}")
    for sub_id, msg in errored:
        print(f"  ERROR  {sub_id} {msg}", file=sys.stderr)
    if errored and args.fail_on_error:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
