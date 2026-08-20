"""Kaggriculture submission entry point.

Two loading contexts have to work:

* Kaggle unpacks the submission into /kaggle_simulations/agent/ and the CWD
  during an episode is NOT the submission root, so that path must be added
  explicitly.
* kaggle_environments loads a file agent by exec'ing its source, which means
  `__file__` is undefined at module level -- hence the getcwd() fallback rather
  than the usual os.path.dirname(__file__).
"""

import os
import sys

_KAGGLE_AGENT_PATH = "/kaggle_simulations/agent/"
if os.path.exists(_KAGGLE_AGENT_PATH):
    _ROOT = _KAGGLE_AGENT_PATH
elif "__file__" in globals():
    _ROOT = os.path.dirname(os.path.abspath(__file__))
else:
    _ROOT = os.getcwd()
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from agent.policy import act  # noqa: E402

try:
    from agent._build_info import BUILD_SHA, BUILD_TAG, BUILD_UTC
except Exception:  # not packaged (local dev / direct checkout run)
    BUILD_SHA, BUILD_TAG, BUILD_UTC = "dev", "dev", "dev"

_FALLBACK = {"farmer": ["PASS"], "hands": [], "market": []}
_announced = False


def agent(obs, config=None):
    """Never raises: an exception here forfeits the whole episode."""
    global _announced
    if not _announced:
        _announced = True
        # Printed once so `kaggle competitions logs <EPISODE_ID> <n>` identifies
        # the exact commit that produced this episode.
        print(f"[build] sha={BUILD_SHA} tag={BUILD_TAG} built={BUILD_UTC}", flush=True)
    try:
        return act(obs)
    except Exception as exc:  # pragma: no cover - defensive
        print(f"[error] {type(exc).__name__}: {exc}", flush=True)
        return _FALLBACK
