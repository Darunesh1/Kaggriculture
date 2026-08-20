## What changed

<!-- One or two sentences. Link the experiment issue: Closes #N -->

## Evidence

<!-- Paste the arena table. A strategy change without one does not get merged. -->

| opponent | n | win% | 95% CI | mean $ (us) | mean $ (them) |
|---|---:|---:|---|---:|---:|

## Checklist

- [ ] Arena run against the current `baselines/` snapshot, not just `starter`
- [ ] CI lower bound clears 50% vs the current baseline (or this is not a strategy change)
- [ ] No network calls, file writes, or external data added — Rule 2.12 forbids
      ingress/egress during an episode
- [ ] `python tools/package.py` passes (builds, unpacks, plays from a clean dir)
- [ ] Per-turn cost still fine on 1.6 vCPU (full 720-turn episode completes in CI)
