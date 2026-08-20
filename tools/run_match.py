#!/usr/bin/env python
"""Run one local episode and report the result.

  python tools/run_match.py                     # main.py vs starter
  python tools/run_match.py --opponent pass --seed 7
  python tools/run_match.py --self               # validation-episode analogue
  python tools/run_match.py --replay replays/x.json --render
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

BUILTINS = ("pass", "random", "starter")


def resolve(name):
    """Built-in agent name, or a path to an agent file."""
    return name if name in BUILTINS else name


def run(left="main.py", right="starter", seed=None, steps=720, render=False, replay=None, quiet=False):
    from kaggle_environments import make

    config = {"episodeSteps": steps}
    if seed is not None:
        config["seed"] = seed
    env = make("kaggriculture", configuration=config, debug=True)
    env.run([resolve(left), resolve(right)])

    final = env.steps[-1]
    rewards = [s["reward"] for s in final]
    statuses = [s["status"] for s in final]

    if replay:
        os.makedirs(os.path.dirname(replay) or ".", exist_ok=True)
        with open(replay, "w") as f:
            json.dump(env.toJSON(), f)
    if render:
        print(env.render(mode="ansi"))

    errored = [i for i, st in enumerate(statuses) if st not in ("DONE", "ACTIVE", "INACTIVE")]
    result = {
        "left": left,
        "right": right,
        "seed": seed,
        "steps": steps,
        "rewards": rewards,
        "statuses": statuses,
        "errored": errored,
        "winner": None if rewards[0] == rewards[1] else (0 if rewards[0] > rewards[1] else 1),
    }
    if not quiet:
        print(json.dumps(result, indent=2))
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--left", default="main.py")
    ap.add_argument("--opponent", "--right", dest="right", default="starter")
    ap.add_argument("--self", action="store_true", help="play main.py against a copy of itself")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--steps", type=int, default=720)
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--replay", default=None)
    ap.add_argument("--require-clean", action="store_true",
                    help="exit non-zero if either agent errored or timed out")
    args = ap.parse_args()

    right = args.left if args.self else args.right
    result = run(args.left, right, args.seed, args.steps, args.render, args.replay)

    if args.require_clean and result["errored"]:
        print(f"FAIL: agents {result['errored']} did not finish cleanly: {result['statuses']}",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
