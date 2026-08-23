#!/usr/bin/env python
"""Play N episodes against one or more opponents and report win rates.

Seats are alternated (each seed is played from both sides) because seat order
is not symmetric in practice -- market orders are processed per player and the
spawn/hire geometry differs. Reporting a win rate without alternating seats
measures the seat as much as the agent.

  python tools/arena.py --games 40 --opponents starter pass
  python tools/arena.py --games 60 --opponents baselines/v1/main.py --markdown
"""

import argparse
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def _play(job):
    """Run one episode. Returns (opponent, score_for_us, our_money, their_money, ok)."""
    left, right, seed, steps, we_are_left = job
    from kaggle_environments import make

    a, b = (left, right) if we_are_left else (right, left)
    env = make("kaggriculture", configuration={"episodeSteps": steps, "seed": seed}, debug=False)
    try:
        env.run([a, b])
    except Exception as exc:
        return (right, 0.0, 0.0, 0.0, False, f"{type(exc).__name__}: {exc}")

    final = env.steps[-1]
    rewards = [s["reward"] or 0.0 for s in final]
    statuses = [s["status"] for s in final]
    us, them = (0, 1) if we_are_left else (1, 0)
    ok = all(st in ("DONE", "INACTIVE") for st in statuses)
    if rewards[us] > rewards[them]:
        score = 1.0
    elif rewards[us] < rewards[them]:
        score = 0.0
    else:
        score = 0.5
    return (right, score, rewards[us], rewards[them], ok, "")


def wilson(wins, n, z=1.96):
    """95% Wilson interval -- honest about small samples, unlike wins/n alone."""
    if n == 0:
        return (0.0, 0.0)
    p = wins / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, centre - half), min(1.0, centre + half))


def run(agent_path, opponents, games, steps, workers, seed0):
    jobs = []
    for opp in opponents:
        for i in range(games):
            # Same seed played from both seats.
            jobs.append((agent_path, opp, seed0 + i // 2, steps, i % 2 == 0))

    results = []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for r in pool.map(_play, jobs):
            results.append(r)

    table = {}
    for opp, score, ours, theirs, ok, err in results:
        t = table.setdefault(opp, {"n": 0, "score": 0.0, "ours": [], "theirs": [], "errors": []})
        t["n"] += 1
        t["score"] += score
        t["ours"].append(ours)
        t["theirs"].append(theirs)
        if not ok or err:
            t["errors"].append(err or "non-clean status")
    return table


def report(table, markdown):
    lines = []
    header = "| opponent | n | win% | 95% CI | mean $ (us) | mean $ (them) | errors |"
    sep = "|---|---:|---:|---|---:|---:|---:|"
    lines.append(header)
    lines.append(sep)
    overall_ok = True
    for opp, t in table.items():
        n = t["n"]
        wr = t["score"] / n if n else 0.0
        lo, hi = wilson(t["score"], n)
        mo = sum(t["ours"]) / n if n else 0
        mt = sum(t["theirs"]) / n if n else 0
        if t["errors"]:
            overall_ok = False
        lines.append(
            f"| `{opp}` | {n} | {wr*100:.1f}% | {lo*100:.1f}–{hi*100:.1f}% | "
            f"{mo:,.0f} | {mt:,.0f} | {len(t['errors'])} |"
        )
    out = "\n".join(lines)
    print(out if markdown else out.replace("|", " ").replace("---", ""))
    for opp, t in table.items():
        for err in t["errors"][:3]:
            print(f"  [error vs {opp}] {err}", file=sys.stderr)
    return overall_ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent", default="main.py")
    ap.add_argument("--opponents", nargs="+", default=["starter"])
    ap.add_argument("--games", type=int, default=20, help="episodes per opponent (split across seats)")
    ap.add_argument("--steps", type=int, default=720)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--seed0", type=int, default=1000)
    ap.add_argument("--markdown", action="store_true")
    ap.add_argument("--json-out", default="")
    ap.add_argument("--min-winrate", type=float, default=None,
                    help="exit non-zero if win rate against any opponent is below this")
    args = ap.parse_args()

    table = run(args.agent, args.opponents, args.games, args.steps, args.workers, args.seed0)
    ok = report(table, args.markdown)

    if args.json_out:
        with open(args.json_out, "w") as f:
            json.dump({o: {k: v for k, v in t.items() if k != "errors"} | {"errors": len(t["errors"])}
                       for o, t in table.items()}, f, indent=2)

    if not ok:
        print("FAIL: at least one episode did not finish cleanly", file=sys.stderr)
        return 1
    if args.min_winrate is not None:
        for opp, t in table.items():
            wr = t["score"] / t["n"] if t["n"] else 0.0
            if wr < args.min_winrate:
                print(f"FAIL: win rate {wr:.2%} vs {opp} below threshold {args.min_winrate:.2%}",
                      file=sys.stderr)
                return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
