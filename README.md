# Kaggriculture

Agent and competition workflow for the Kaggle [Kaggriculture](https://www.kaggle.com/competitions/kaggriculture)
simulation competition (30-day farming season, 720 turns, most coins wins).

> **Keep this repository private until the competition closes.** Rule 3.6.b permits
> public sharing of competition code only if it is *also* shared on the Kaggle forums
> for every participant. It goes public after the Final Submission Deadline —
> a winner has to supply a public repo with reproduction instructions anyway (Rule 2.8).

## Deadlines

| date | what |
|---|---|
| 2026-09-23 | Entry deadline **and** team merger deadline |
| 2026-09-30 | Final submission deadline |
| ~2026-10-15 | Episodes stop; Bradley-Terry leaderboard is final |

5 submissions/day. **Only the newest 2 play episodes** — submitting carelessly retires
your best agent. `tracking/submissions.csv` always says which 2 are live.

## Setup

```bash
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python -e ".[dev]"
```

Kaggle credentials (needed only for submitting and tracking):

```bash
mkdir -p ~/.kaggle && nano ~/.kaggle/access_token && chmod 600 ~/.kaggle/access_token
```

## Daily loop

```bash
# 1. play a game
.venv/bin/python tools/run_match.py --opponent starter --seed 1

# 2. measure a change properly (seats alternated, Wilson CI)
.venv/bin/python tools/arena.py --games 60 --opponents starter baselines/v1/main.py --markdown

# 3. check it survives packaging exactly as Kaggle will load it
.venv/bin/python tools/package.py

# 4. tag, submit, and record it
bash tools/submit.sh "hired hands on the carrot loop"
```

Work happens on `exp/<slug>` branches with a PR into `main`, even solo — the PR is where
the arena table lives, next to the diff that produced it.

## How tracking works

The **git tag is the join key**. `tools/submit.sh` submits with the description
`sub/2026-08-21-a | message`; `tools/sync_tracking.py` parses that tag back out of the
Kaggle API and resolves the SHA locally. Nothing is transcribed by hand.

`tools/package.py` stamps the SHA into `agent/_build_info.py`, and `main.py` prints it on
the first turn — so `kaggle competitions logs <EPISODE_ID> 0` on a replay from three weeks
ago tells you exactly which commit played it.

`.github/workflows/track.yml` runs every 6 hours and commits:

- `tracking/submissions.csv` — the ledger, including the `active` flag and the real
  win/loss/tie record (more trustworthy than the noisy rating)
- `tracking/episodes.csv` — one row per episode, for win-rate confidence intervals
- `tracking/leaderboard.md` — rank snapshot

An errored submission opens an issue automatically.

## Layout

```
main.py               submission entry point (handles /kaggle_simulations/agent/)
agent/                config.py (env constants) · economy.py (price model) · policy.py
baselines/vN/         frozen, self-contained snapshots — never edit, or past results stop meaning anything
tools/                run_match · arena · merge_arena · package · freeze_baseline · sync_tracking · submit.sh · setup_github.sh
tracking/             written by the sync workflow
notes/experiments.md  append-only lab notebook
```

## One-time GitHub setup

```bash
GITHUB_TOKEN=ghp_xxx REPO=Darunesh1/Kaggriculture bash tools/setup_github.sh
```

Creates labels and the deadline milestones, then prints the four manual steps: making the
repo private, adding the `KAGGLE_API_TOKEN` secret and `KAGGLE_TEAM` variable, and
protecting `main`.

## Agent status

`baselines/v1` — single-farmer carrot loop over 9 plots. 100% vs `starter` and `pass`
(n=8, seats alternated), ~$5.5k–6.7k final. It exists to be beaten; the strategy backlog
with the market-depth arithmetic is in `notes/experiments.md`.

The decision-making core beyond this (heuristic scheduler vs. rollout search) is still open.
