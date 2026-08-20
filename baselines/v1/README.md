# baseline v1

Introduced in `c7a0a52` ("Set up competition workflow: agent scaffold, arena, and
Kaggle tracking"). Content is a snapshot of `agent/{config,economy,policy}.py` as
of that commit.

Self-contained single file. Never edit or regenerate — arena results recorded
against it would stop being comparable.

Sanity check (both should hold for as long as v1 is a valid reference point):

```
python tools/arena.py --games 12 --opponents baselines/v1/main.py   # ~50% on the commit it was frozen from
PYTHONPATH= python -c "from kaggle_environments import make; \
  env=make('kaggriculture',configuration={'episodeSteps':720,'seed':1}); \
  env.run(['baselines/v1/main.py','starter']); \
  print([s['reward'] for s in env.steps[-1]])"   # [6152.0, 3509.0]
```
