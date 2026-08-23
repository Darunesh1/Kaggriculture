# tracking/

Written by `tools/sync_tracking.py` (run on a schedule by `.github/workflows/track.yml`).
Do not hand-edit: the next sync overwrites these files.

## submissions.csv

One row per Kaggle submission.

| column | meaning |
|---|---|
| `kaggle_sub_id` | Kaggle's submission id — the argument to `kaggle competitions episodes` |
| `tag` | git tag, parsed out of the submission description |
| `sha` | commit the tag points at, resolved locally |
| `active` | **only the newest 2 submissions play episodes.** `false` means retired |
| `status` | `COMPLETE`, `PENDING`, `ERROR` — `ERROR` opens an issue automatically |
| `lb_score` | current leaderboard rating (noisy; prefer the win columns) |
| `n_episodes` / `wins` / `losses` / `ties` | actual played record, the honest signal |

## episodes.csv

One row per episode, append-only in practice. Lets you compute a win-rate
confidence interval per submission and see *which* opponents beat us.

## leaderboard.md

Snapshot of rank and the top of the board at the last sync.
