#!/usr/bin/env python
"""Merge sharded arena JSON into one win-rate table.

Sharding the arena across runners is only useful if the shards are recombined
into a single sample -- four separate 15-game tables say much less than one
60-game table with a confidence interval.

  python tools/merge_arena.py shards --out summary.md
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.arena import wilson  # noqa: E402


def collect(root):
    merged = {}
    for dirpath, _dirs, files in os.walk(root):
        for name in files:
            if not name.endswith(".json"):
                continue
            with open(os.path.join(dirpath, name)) as f:
                try:
                    data = json.load(f)
                except json.JSONDecodeError:
                    continue
            for opp, t in data.items():
                m = merged.setdefault(opp, {"n": 0, "score": 0.0, "ours": [], "theirs": [], "errors": 0})
                m["n"] += t.get("n", 0)
                m["score"] += t.get("score", 0.0)
                m["ours"] += t.get("ours", [])
                m["theirs"] += t.get("theirs", [])
                m["errors"] += t.get("errors", 0)
    return merged


def render(merged):
    lines = ["## Arena results", "",
             "| opponent | n | win% | 95% CI | mean $ (us) | mean $ (them) | errors |",
             "|---|---:|---:|---|---:|---:|---:|"]
    for opp, t in sorted(merged.items()):
        n = t["n"] or 1
        wr = t["score"] / n
        lo, hi = wilson(t["score"], t["n"])
        mo = sum(t["ours"]) / n
        mt = sum(t["theirs"]) / n
        lines.append(f"| `{opp}` | {t['n']} | {wr*100:.1f}% | {lo*100:.1f}–{hi*100:.1f}% | "
                     f"{mo:,.0f} | {mt:,.0f} | {t['errors']} |")
    lines += ["",
              "_A change is only worth shipping if the CI lower bound clears 50% "
              "against the current baseline._"]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    merged = collect(args.root)
    out = render(merged)
    print(out)
    if args.out:
        with open(args.out, "w") as f:
            f.write(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
