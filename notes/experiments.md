# Experiment log

Append-only. One entry per idea that got measured, newest last. Anything with a
number in it belongs here; discussion belongs in the linked issue.

Format:

```
## YYYY-MM-DD — short title (#issue, tag)
Hypothesis:
Change:
Result: win% vs <baseline> (n=..), mean $ ours/theirs
Decision: ship | reject | park
```

---

## 2026-08-20 — baseline v1: single-farmer carrot loop (tag: unshipped)

Hypothesis: a farmer that works ~9 adjacent plots on a 4-day carrot cycle beats
the built-in `starter`, which farms a single tile.

Change: `agent/policy.py` — nearest-task-first over a compact plot block
(harvest > water > plant > dig), bulk-sell the shed each turn, keep a seed buffer.

Result: 100% vs `starter` and vs `pass` (n=8 each, seats alternated);
mean $ 5,492 vs 3,412 and 6,745 vs 3,000. Mirror match 50.0%, so the arena is
not seat-biased.

Decision: ship as the v1 baseline.

### Backlog (measured against v1, not against `starter`)

Rough estimates from the published tables — all unverified, each needs its own
experiment issue:

- **Hired hands.** `HIRE` costs `fib(n)` coins: 10 hands/day is ~143 coins for
  240 extra actions. Labour looks near-free; land, the 100-item shed cap and
  market depth should bind first. Likely the single biggest win.
- **Animals + fertilizer.** Every surviving animal makes 1 fertilizer/day
  (~$100 base) regardless of feeding, on top of its product. One
  `COLLECT_FERTILIZER` action may be the best coins-per-action in the game.
- **Market depth is the real cap.** Integrating the price curve from I0 to the
  $1 floor: melon ≈ $26k, fertilizer ≈ $25k, wheat/egg effectively unbounded,
  but milk ≈ $6k, wool ≈ $8k, strawberry ≈ $4k. Premium goods crash fast —
  production mix should follow depth, not base price.
- **Land.** Quadrants cost $1k/$2k/$4k for 75 extra tiles.
- **Hinge resources.** Carrot/tomato/egg prices spike once town demand drains
  inventory past T. Watch `unlocked_shops` and hold stock rather than dumping.
